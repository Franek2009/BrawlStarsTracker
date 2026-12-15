import argparse
import json
import os
from pathlib import Path
from . import client, history


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["demo", "sync", "import", "validate", "export", "dry-run"])
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--root", type=Path, default=Path(".bst"))
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == "dry-run":
        print("Offline: catalog + two profiles + two logs → SQLite → data.json. No publication.")
        return
    if args.action == "demo":
        from .demo import generate
        history.atomic(Path("docs/data.json"), generate())
        Path("docs/data.json").chmod(0o644)
    elif args.action in ("import", "validate"):
        history.require(args.file.stat().st_size <= history.LIMIT)
        data = json.loads(args.file.read_bytes())
        if args.action == "validate":
            history.validate(data, data["demo"])
        else:
            history.run(args.root, lambda: data)
    else:
        history.run(args.root, client.collect if args.action == "sync" else None)
    print("BST OK")


if __name__ == "__main__":
    try:
        main()
    except client.Failure as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("BST failed: " + type(error).__name__) from None
