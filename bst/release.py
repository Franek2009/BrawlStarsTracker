"""Offline publication gates. Never ship .git or content outside the reviewed list."""
import argparse
import hashlib
import gzip
import json
import os
import re
import subprocess
from pathlib import Path

from .demo import generate
from .history import LIMIT, validate
from .model import require, tags, encode
from .paths import approved_repository

ASSETS = "index.html app.js stats.js style.css art.json .nojekyll".split()
FILES = set(""".gitignore LICENSE README.md DATA.md OPERATIONS.md MIGRATION.md bst/access.py players.example.json
bst/__init__.py bst/__main__.py bst/client.py bst/demo.py bst/model.py bst/history.py
bst/publish.py bst/paths.py bst/release.py
deploy/bst-sync.service deploy/bst-sync.timer deploy/bst-publish.service deploy/bst-alert@.service
tests/__init__.py tests/test_deployment.py tests/test_offline.py tests/test_multiplayer.py
tests/test_release.py tests/browser.mjs tests/stats.mjs docs/CODEBASE_MAP.md docs/data.json""".split())
FILES.update("docs/"+x for x in ASSETS)


def git(root, *args):
    return subprocess.run(["git", "-C", root, "--no-replace-objects", *args],
                          check=True, capture_output=True, timeout=60).stdout


def contents(root, names):
    files = {}
    for name in sorted(names):
        path = root / name
        require(not path.is_symlink() and path.resolve() == root.resolve()/name and path.is_file())
        files[name] = path.read_bytes()
    return files


def fingerprint(files):
    return hashlib.sha256(json.dumps({k: hashlib.sha256(v).hexdigest() for k,v in files.items()},
                                     sort_keys=True).encode()).hexdigest()


def check_snapshot(root):
    files = contents(root, FILES)
    require(files["docs/data.json"] == generate())
    require(json.loads(files["players.example.json"]) == {"players":["#DEMO01","#DEMO02","#DEMO03"]})
    for content in files.values():
        require(not re.search(rb"#[0289PYLQGRJCUV]{7,20}\b", content, re.I))
        require(not re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY|(?:gh[pousr]_|github_pat_)[a-zA-Z0-9_]{24,}|eyJ[\w-]{15,}\.[\w-]+\.", content))
    return files


def write_new(out, files):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, value in files.items():
        path = out/name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as f:
            f.write(value)
    exact(out, files)


def exact(root, files):
    names = {p.relative_to(root).as_posix() for p in root.rglob("*") if not p.is_dir() or p.is_symlink()}
    require(names == set(files) and contents(root, names) == files)


def audit(root, ledger, out):
    """External ledger maps reviewed commit ids to approved tree fingerprints."""
    require(not git(root, "status", "--porcelain", "--untracked-files=all"))
    require(git(root, "rev-parse", "--is-shallow-repository").strip() == b"false")
    require(not git(root, "tag", "--list"))
    refs = git(root, "rev-list", "--all").decode().splitlines()
    require(refs and set(refs) == set(ledger))
    for revision in refs:
        tree = git(root, "ls-tree", "-r", "-z", revision).split(b"\0")[:-1]
        objects = {}
        for record in tree:
            meta, name = record.split(b"\t",1)
            mode, kind, oid = meta.split()
            require(mode == b"100644" and kind == b"blob" and name.decode() in FILES)
            objects[name.decode()] = oid
        require(set(objects) == FILES)
        # Compare approved trees before accepting the history, including deleted content.
        files = {k:git(root, "cat-file", "blob", oid.decode()) for k,oid in objects.items()}
        require(fingerprint(files) == ledger[revision])
    current = check_snapshot(root)
    require(fingerprint(current) == ledger[git(root, "rev-parse", "HEAD").decode().strip()])
    public = {k[5:]:v for k,v in current.items() if k.startswith("docs/")}
    if not out.exists():
        write_new(out, public)
    exact(out, public)


def private_config(root):
    cfg = json.loads(contents(root, ["private.json"])["private.json"])
    require(set(cfg) == {"release","mode"} and cfg["mode"] in ("probe","private","pages"))
    require(re.fullmatch("[a-f0-9]{40}",cfg["release"]))
    require(git(root,"ls-tree","HEAD","source").decode().strip() ==
            "160000 commit "+cfg["release"]+"\tsource")
    return cfg


def split_data(content, limit=24*1024**2):
    if len(content)<=limit:
        return {"data.json":content}
    packed = gzip.compress(content,mtime=0)
    chunks = [packed[i:i+limit] for i in range(0,len(packed),limit)]
    return {"data.json":json.dumps({"encoding":"gzip","parts":len(chunks)}).encode(),
            **{f"part-{i}.bin":part for i,part in enumerate(chunks)}}


def pinned_assets(root, cfg):
    source = root/"source"
    require(git(source,"rev-parse","HEAD").decode().strip()==cfg["release"])
    require(not git(source,"status","--porcelain","--untracked-files=all"))
    require(not git(root,"status","--porcelain","--untracked-files=all"))
    return contents(source/"docs", ASSETS)


def pages_payload(root, payload, approval):
    """Consent names one immutable repository and an exact set of profiles."""
    require(approval["scope"] == "public-pages-v1")
    approved_repository(approval["url"], approval["repository_id"])
    allowed = set(tags(approval["players"], live=True))
    require(json.loads(contents(root, ["players.json"])["players.json"]) == {"players":approval["players"]})
    data = json.loads(payload)
    validate(data)
    require(set(data["active"]) == allowed)
    # Reject duplicate keys, alternate encodings and content outside the projection.
    require(encode(data).encode() == payload)


def pages_files(root, payload=None, approval=None):
    cfg = private_config(root)
    require(cfg["mode"] in ("probe","pages"))
    if cfg["mode"] == "pages":
        require(approval is not None and payload is not None)
        pages_payload(root, payload, approval)
    else:
        require(payload is None and approval is None)
        payload = generate()
    files = pinned_assets(root,cfg)
    header = b'<meta name="robots" content="noindex, nofollow, noarchive" />'
    html = files["index.html"]
    marker = b'<meta charset="utf-8" />'
    require(html.count(marker)==1)
    files["index.html"] = html.replace(marker, marker+b"\n  "+header)
    files["data.json"] = payload
    return files


def audit_pages(root, approval):
    directory = root/"docs"
    require(not directory.is_symlink())
    payload = contents(directory, ["data.json"])["data.json"] if approval is not None else None
    files = pages_files(root, payload, approval)
    exact(directory, files)
    # Verify the committed bytes as well as the working tree, including Git filters.
    tree = git(root,"ls-tree","-r","-z","HEAD","docs").split(b"\0")[:-1]
    require(len(tree)==len(files))
    for row in tree:
        meta, name = row.split(b"\t",1)
        mode,kind,oid = meta.split()
        require(mode==b"100644" and kind==b"blob")
        require(git(root,"cat-file","blob",oid.decode()) == files[name.decode().removeprefix("docs/")])


def build(root, out, verified=False):
    cfg = private_config(root)
    require(cfg["mode"] in ("probe","private"))
    files = pinned_assets(root,cfg)
    if cfg["mode"] == "probe":
        data = generate()
    else:
        require(verified)
        data = contents(root,["data.json"])["data.json"]
        validate(json.loads(data))
    files.update(split_data(data))
    files["_headers"] = b"/*\n  Cache-Control: private, no-store\n  X-Robots-Tag: noindex\n"
    write_new(out, files)


def preview_server(root, revision, state, port=8765):
    """Expose the current export and approved UI only, without directory serving."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from .paths import private

    require(re.fullmatch(r"[a-f0-9]{40}", revision or ""))
    types = {"/index.html": "text/html", "/app.js": "text/javascript",
             "/stats.js": "text/javascript", "/style.css": "text/css",
             "/art.json": "application/json"}
    assets = {path: git(root, "show", revision + ":docs" + path) for path in types}
    types["/data.json"] = "application/json"

    def export_bytes():
        file = private(private(state, 0o700) / "data.json", 0o600)
        require(file.stat().st_size <= LIMIT)
        content = file.read_bytes()
        validate(json.loads(content))
        return content

    export_bytes()

    class Preview(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Even a rejected URL could contain private data.

        def do_GET(self):
            path = "/index.html" if self.path == "/" else self.path
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or path not in types:
                return self.send_error(404)
            try:
                content = export_bytes() if path == "/data.json" else assets[path]
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
                return self.send_error(503)
            self.send_response(200)
            self.send_header("Content-Type", types[path] + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(content)

    return ThreadingHTTPServer(("127.0.0.1", port), Preview)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["review","snapshot","audit","build","pages","audit-pages","preview"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--approved")
    args = parser.parse_args()
    root = Path.cwd()
    if args.action == "preview":
        from .paths import state
        with preview_server(root, args.approved, state()) as server:
            print("BST http://127.0.0.1:8765/  (Ctrl+C)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    elif args.action == "audit":
        audit(root,json.loads(args.ledger.read_bytes()),args.out)
    elif args.action in ("pages","audit-pages"):
        from . import paths
        cfg = private_config(root)
        approval = json.loads(paths.config("pages-approved").read_bytes()) if cfg["mode"]=="pages" else None
        if args.action == "audit-pages":
            audit_pages(root, approval)
        else:
            require(args.out is not None and (args.data is None) == (cfg["mode"]=="probe"))
            payload = args.data.read_bytes() if args.data else None
            write_new(args.out,pages_files(root,payload,approval))
    elif args.action == "build":
        build(root,args.out,os.getenv("BST_ACCESS_VERIFIED")=="yes" and
              os.getenv("CF_PAGES_BRANCH")=="main")
    else:
        files = check_snapshot(root)
        if args.action == "review":
            print(fingerprint(files))
        else:
            require(fingerprint(files)==args.approved)
            write_new(args.out,files)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit("BST release blocked: "+type(error).__name__) from None
