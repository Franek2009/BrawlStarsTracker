import argparse
import json
import os
from pathlib import Path
from . import client, history, paths


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["demo", "sync", "import", "validate", "export", "migrate", "dry-run"])
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    args.root = args.root or (Path(".bst-import") if args.action == "import" else paths.state())
    os.umask(0o077)
    if args.action == "dry-run":
        print("Offline: catalog + two profiles + two logs → SQLite → data.json. No publication.")
        return
    if args.action == "demo":
        from .demo import generate
        target = Path("docs/data.json")
        if target.exists():
            history.require(json.loads(target.read_bytes()).get("demo") is True)
        history.atomic(target, generate())
        Path("docs/data.json").chmod(0o644)
    elif args.action in ("import", "validate"):
        history.require(args.file.stat().st_size <= history.LIMIT)
        data = json.loads(args.file.read_bytes())
        if args.action == "validate":
            history.validate(data, data["demo"])
        else:
            history.run(args.root, lambda: data, offline=True)
    elif args.action == "migrate":
        history.require(args.file and not args.file.exists())
        history.copy_archive(args.root, args.file)
    elif args.action == "sync":
        paths.config("api-token")
        paths.private(args.root, 0o700)
        tracked = history.tags(json.loads(paths.config("players.json").read_bytes())["players"], live=True)
        history.run(args.root, lambda: client.collect(tracked))
    else:
        history.run(args.root)
    print("BST OK")


if __name__ == "__main__":
    try:
        main()
    except client.Failure as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("BST failed: " + type(error).__name__) from None
