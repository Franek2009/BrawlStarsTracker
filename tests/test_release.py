import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bst import access, release
from bst.history import validate

PROJECT = Path(__file__).resolve().parents[1]


def git(path, *args):
    return release.git(path,"-c","core.hooksPath=/dev/null",*args).decode().strip()


def commit(root):
    git(root,"add","--all")
    git(root,"commit","-qm","Synthetic release")
    return git(root,"rev-parse","HEAD")


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.public = self.root/"public"
        self.out = self.root/"out"

    def test_public_gate(self):
        clean = release.check_snapshot(PROJECT)
        release.write_new(self.public, clean)
        git(self.public,"init","-b","main")
        rev = commit(self.public)
        ledger = {rev: release.fingerprint(clean)}
        release.audit(self.public,ledger,self.out)
        (self.out/"extra").touch()
        with self.assertRaises(ValueError):
            release.audit(self.public,ledger,self.out)
        file = self.public/"docs/data.json"
        demo = file.read_bytes()
        file.write_bytes(demo.replace(b"Pixel", b"Altered"))
        with self.assertRaises(ValueError):
            release.check_snapshot(self.public)
        file.write_bytes(demo.replace(b'"demo":true',b'"demo":false'))
        with self.assertRaises(ValueError):
            release.check_snapshot(self.public)
        commit(self.public)
        file.write_bytes(demo)
        restored = commit(self.public)
        ledger[restored] = ledger[rev]
        with self.assertRaises(ValueError):
            release.audit(self.public,ledger,self.root/"second")

    def test_private_rollout(self):
        root = self.root/"private"
        root.mkdir()
        git(root,"init","-b","main")
        source = root/"source"
        release.write_new(source, release.check_snapshot(PROJECT))
        git(source,"init","-b","main")
        revision = commit(source)
        cfg = root/"private.json"
        cfg.write_text(json.dumps({"release":revision,"mode":"probe"}))
        commit(root)
        release.build(root,self.out)
        validate(json.loads((self.out/"data.json").read_bytes()), True)
        fake = (self.out/"data.json").read_bytes().replace(b'"demo":true',b'"demo":false')
        (root/"data.json").write_bytes(fake)
        cfg.write_text(json.dumps({"release":revision,"mode":"private"}))
        commit(root)
        with self.assertRaises(ValueError):
            release.build(root,self.root/"bad")
        release.build(root,self.root/"live",True)
        self.assertEqual((self.root/"live/data.json").read_bytes(), fake)
        self.assertFalse((self.root/"live/private.json").exists())
        (source/"README.md").write_text("update")
        next_rev = commit(source)
        with self.assertRaises(ValueError):
            release.build(root,self.root/"next", True)
        cfg.write_text(json.dumps({"release":next_rev,"mode":"private"}))
        commit(root)
        release.build(root,self.root/"next", True)
        self.assertEqual((root/"data.json").read_bytes(),fake)
        self.assertEqual((self.root/"next/data.json").read_bytes(),fake)

    def test_anonymous_redirects(self):
        with patch.object(access.http.client,"HTTPSConnection") as https:
            response = https.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://fake.cloudflareaccess.com/cdn-cgi/access/login/example"
            access.check("demo","fake",["sample","branch"])
            self.assertEqual(https.call_count,3*(len(release.ASSETS)+1))
            response.status = 200
            with self.assertRaises(ValueError):
                access.check("demo","fake",["sample"])
            response.status = 302
            response.getheader.return_value = "https://wrong.invalid/"
            with self.assertRaises(ValueError):
                access.check("demo","fake",["sample"])

    def test_public_destination_denied(self):
        from bst import publish
        url = "git@github.com:example/demo-Private.git"
        with patch.object(publish,"os") as system, patch.object(publish.http.client,"HTTPSConnection") as https:
            system.environ={"CREDENTIALS_DIRECTORY":str(self.root)}
            (self.root/"visibility").write_text("synthetic-offline-only")
            res = https.return_value.getresponse.return_value
            res.status=200
            obj={"id":123,"full_name":"example/demo-Private","private":False,"visibility":"public"}
            res.read.return_value=json.dumps(obj).encode()
            with self.assertRaises(ValueError):
                publish.verify_private(url, 123)
            obj.update(private=True,visibility="private")
            res.read.return_value=json.dumps(obj).encode()
            publish.verify_private(url, 123)
            for res.status in (302,403,404,429,500):
                with self.assertRaises(ValueError):
                    publish.verify_private(url, 123)

    def test_local_preview(self):
        from http.client import HTTPConnection
        from threading import Thread

        release.write_new(self.public, release.check_snapshot(PROJECT))
        git(self.public, "init", "-b", "main")
        revision = commit(self.public)
        (self.public/"docs/app.js").write_text("unreviewed")
        state = self.root / "state"
        state.mkdir(mode=0o700)
        export = state / "data.json"
        sample = json.loads((self.public/"docs/data.json").read_bytes())
        sample["demo"] = False  # Synthetic fixture in the collector's export format.
        export.write_text(json.dumps(sample))
        export.chmod(0o600)
        (state/"history.sqlite").write_text("fixture")
        with self.assertRaises(ValueError):
            release.preview_server(self.public, "HEAD", state, 0)
        with release.preview_server(self.public, revision, state, 0) as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            thread = Thread(target=server.serve_forever)
            thread.start()

            def get(path, status, headers=None):
                conn = HTTPConnection(*server.server_address, timeout=3)
                try:
                    conn.request("GET", path, headers=headers or {})
                    response = conn.getresponse()
                    self.assertEqual(response.status, status)
                    if status == 200:
                        self.assertEqual(response.getheader("Cache-Control"), "no-store")
                    return response.read()
                finally:
                    conn.close()

            try:
                self.assertEqual(get("/", 200), get("/index.html", 200))
                for name in ("app.js", "style.css", "stats.js", "art.json"):
                    self.assertEqual(get("/"+name, 200), (PROJECT/"docs"/name).read_bytes())
                for path in ("/history.sqlite", "/players.json", "/latest-private.json",
                             "/../data.json", "/.git/config", "/api-token", "/data.json?x"):
                    get(path, 404)
                get("/data.json", 404, {"Host":"example.invalid"})
                self.assertEqual(get("/data.json", 200), export.read_bytes())
                sample["failures"] += 1
                export.write_text(json.dumps(sample))
                self.assertEqual(json.loads(get("/data.json", 200)), sample)
                export.write_text('{"unexpected":"fixture"}')
                get("/data.json", 503)
                export.write_text(json.dumps(sample))
                export.chmod(0o644)
                get("/data.json", 503)
                export.unlink()
                export.symlink_to(state/"history.sqlite")
                get("/data.json", 503)
            finally:
                server.shutdown()
                thread.join()

    def test_big_assets(self):
        import gzip
        content = b"example synthetic data"*100
        files = release.split_data(content, 20)
        count = json.loads(files["data.json"])["parts"]
        self.assertEqual(gzip.decompress(b"".join(files[f"part-{i}.bin"] for i in range(count))),content)

    def test_pages_projection_and_sync(self):
        from contextlib import chdir
        from bst import publish
        from bst.model import encode
        root = self.root / "private"
        root.mkdir()
        git(root,"init","-b","main")
        source = root/"source"
        release.write_new(source,release.check_snapshot(PROJECT))
        git(source,"init","-b","main")
        revision=commit(source)
        cfg=root/"private.json"
        cfg.write_text(json.dumps({"release":revision,"mode":"probe"}))
        commit(root)
        probe=release.pages_files(root)
        self.assertIn(b"noindex",probe["index.html"])
        self.assertNotIn(b"noindex",(source/"docs/index.html").read_bytes())
        self.assertEqual(set(probe),set(release.ASSETS)|{"data.json"})
        self.assertTrue(json.loads(probe["data.json"])["demo"])
        with self.assertRaises(ValueError):
            release.pages_files(root,b"{}")
        cfg.write_text(json.dumps({"release":revision,"mode":"pages"}))
        players=["#PYQ","#LGR","#RLY"]
        approval={"scope":"public-pages-v1","url":"git@github.com:example/my-team.git",
                  "repository_id":234,"players":players}
        (root/"players.json").write_text(json.dumps({"players":players}))
        commit(root)
        fake=probe["data.json"].decode()
        for i,tag in enumerate(players,1):
            fake=fake.replace(f"#DEMO0{i}",tag)
        data=json.loads(fake)
        data["demo"]=False
        live=encode(data).encode()
        with self.assertRaises(ValueError):
            release.pages_files(root,live)
        with self.assertRaises(ValueError):
            release.pages_files(root,live,dict(approval,players=players[:2]))
        with self.assertRaises(ValueError):
            release.build(root,self.out,True)
        files=release.pages_files(root,live,approval)
        release.write_new(root/"docs",files)
        anchor=commit(root)
        (root/".git/bst-approved").write_text(anchor)
        release.audit_pages(root,approval)
        self.assertEqual(set(files),set(probe))
        self.assertFalse(any(f in files for f in ["players.json","private.json","history.sqlite","api-token"]))
        (root/"docs/extra.txt").write_text("extra")
        with self.assertRaises(ValueError):
            release.audit_pages(root,approval)
        (root/"docs/extra.txt").unlink()
        data["history"][-1]["players"][0]["trophies"] += 1
        self.out.write_bytes(encode(data).encode())
        attempts=[]
        def receive(sha):
            release.audit_pages(root,approval)
            attempts.append(sha)
            if len(attempts)==1:
                raise ConnectionError
        with chdir(root):
            with self.assertRaises(ConnectionError):
                publish.publish(self.out,receive,file="docs/data.json",approval=approval)
            publish.publish(self.out,receive,file="docs/data.json",approval=approval)
            publish.publish(self.out,receive,file="docs/data.json",approval=approval)
        self.assertEqual(len(attempts),2)
        self.assertEqual(attempts[0],attempts[1])
        self.assertEqual(git(root,"diff","--name-only",anchor,"HEAD"),"docs/data.json")

    def test_approved_names(self):
        for name in ("demo-Private", "my-team", "TeamVsTeam", "my.team_v2"):
            url = f"git@github.com:example/{name}.git"
            self.assertEqual(release.approved_repository(url, 42), "example/" + name)
        for url in ("git@github.com:example/../team.git", "git@github.com:example/...git",
                    "git@github.com:example/team.git?ref=main", "git@github.com:example/team.git\n",
                    "git@github.com.invalid:example/team.git", "https://github.com/example/team.git",
                    "git@github.com:example/team.git.git", "git@github.com:example/%.git"):
            with self.assertRaises(ValueError):
                release.approved_repository(url, 42)
        for value in (None, True, 0, -1, "42", 42.0):
            with self.assertRaises(ValueError):
                release.approved_repository("git@github.com:example/team.git", value)

    def test_destination_id(self):
        from bst import publish
        with patch.object(publish,"os") as system, patch.object(publish.http.client,"HTTPSConnection") as https:
            system.environ={"CREDENTIALS_DIRECTORY":str(self.root)}
            (self.root/"visibility").write_text("synthetic-offline-only")
            response=https.return_value.getresponse.return_value
            response.status=200
            url = "git@github.com:example/my-team.git"
            metadata = dict(id=321, private=True, visibility="private", full_name="example/my-team")
            for changes in (dict(id=123), dict(id=None), dict(full_name="another/my-team"),
                            dict(full_name="example/renamed"), dict(visibility="public"), dict(private=False)):
                response.read.return_value = json.dumps(metadata | changes).encode()
                with self.assertRaises(ValueError):
                    publish.verify_private(url, 321)
            response.read.return_value = json.dumps(metadata).encode()
            publish.verify_private(url, 321)
            self.assertEqual(https.return_value.request.call_args.args,
                             ("GET", "/repos/example/my-team"))
