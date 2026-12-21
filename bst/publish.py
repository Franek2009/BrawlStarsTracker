"""Run only in the enrolled, dedicated publication working tree."""
import fcntl
import json
import http.client
import ssl
import os
import subprocess
from pathlib import Path
from . import paths
from .history import atomic, validate, LIMIT
from .model import require

FILE = "data.json"


def git(*args):
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args],
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=120).stdout.decode().strip()


def verify_private(url, repository_id):
    """Future owner-authorized publishing only. Fail closed on any ambiguity."""
    name = paths.approved_repository(url, repository_id)
    credential = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "visibility"
    token = credential.read_text().strip()
    require(len(token) >= 20 and token.isascii() and token.isprintable())
    conn = http.client.HTTPSConnection("api.github.com", timeout=12, context=ssl.create_default_context())
    try:
        conn.request("GET", "/repos/"+name, headers={"Authorization":"Bearer "+token,
                     "User-Agent":"BST-visibility", "Accept":"application/vnd.github+json"})
        response = conn.getresponse()
        require(response.status == 200)
        metadata = json.loads(response.read(262144))
        require(type(metadata.get("id")) is int and metadata["id"] == repository_id)
        require(metadata.get("private") is True and metadata.get("visibility") == "private"
                and metadata.get("full_name") == name)
    finally:
        conn.close()


def send(commit, url, repository_id):
    # No implicit push URLs or refspecs. The owner pins an SSH URL outside the repo.
    require(git("ls-remote", "--get-url", url) == url)
    verify_private(url,repository_id)
    git("push", url, commit + ":refs/heads/main")


def publish(source, transport, *, file=FILE, approval=None):
    require(file in (FILE,"docs/data.json"))
    require((file=="docs/data.json") == (approval is not None))
    directory = Path(".git")
    with (directory / "bst.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        anchor = directory / "bst-approved"
        pending = directory / "bst-pending"
        require(git("symbolic-ref", "HEAD") == "refs/heads/main")
        require(not any((directory / k).exists() for k in
                        ["MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer"]))
        head = git("rev-parse", "HEAD")
        require(not git("status", "--porcelain", "--untracked-files=all"))
        if approval is not None:
            from .release import audit_pages, pages_payload
            audit_pages(Path.cwd(), approval)
        if pending.exists():
            require(head == pending.read_text())
            transport(head)
            atomic(anchor, head.encode())
            pending.unlink()
        require(anchor.read_text().strip() == head)
        target = Path(file)
        require(not target.is_symlink() and not target.parent.is_symlink() and target.is_file())
        require(git("ls-files", "--", file) == file)
        require(not source.is_symlink() and source.is_file() and source.stat().st_size <= LIMIT)
        content = source.read_bytes()
        validate(json.loads(content))
        if approval is not None:
            pages_payload(Path.cwd(), content, approval)
        if target.read_bytes() == content:
            return
        atomic(target, content)
        git("add", "--", file)
        require(git("diff", "--cached", "--name-only") == file)
        git("commit", "--only", "-m", "Update BST history", "--", file)
        commit = git("rev-parse", "HEAD")
        require(git("rev-parse", "HEAD^") == head and git("diff", "--name-only", head, commit) == file)
        atomic(pending, commit.encode())
        transport(commit)
        atomic(anchor, commit.encode())
        pending.unlink()


def main():
    url = paths.config("private-url").read_text().strip()
    paths.github_repository(url)
    require(Path.cwd() == Path.home() / ".local/share/bst-publish/repo")
    from .release import private_config
    mode = private_config(Path.cwd())["mode"]
    require(mode in ("private","pages"))
    source = paths.private(paths.state(), 0o700) / "data.json"
    paths.config("visibility-token")
    paths.private(source, 0o600)
    gate = "pages-approved" if mode == "pages" else "access-verified"
    approval = json.loads(paths.config(gate).read_bytes())
    require(approval["url"] == url)
    repository_id = approval["repository_id"]
    paths.approved_repository(url, repository_id)
    if mode == "pages":
        from .release import audit_pages

        def transport(commit):
            audit_pages(Path.cwd(),approval)
            send(commit, url, repository_id)

        publish(source,transport,file="docs/data.json",approval=approval)
    else:
        require(set(approval) == {"url", "repository_id"})
        publish(source, lambda commit: send(commit, url, repository_id))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Exception as error:
        raise SystemExit("BST publication failed: " + type(error).__name__) from None
