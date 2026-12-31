"""Record or compare a generated project: relative path, byte size and SHA-256.

All regular files are included; filesystem metadata is not recorded.

    python golden.py record <folder> <out.json>
    python golden.py compare <folder> <golden.json>
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys


def snapshot(folder):
    if not folder.is_dir():
        raise ValueError(f"not a directory: {folder}")
    rows = []
    for path in folder.rglob("*"):
        if path.is_file():
            with path.open("rb") as stream:
                size = os.fstat(stream.fileno()).st_size
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            rows.append({"path": path.relative_to(folder).as_posix(), "size": size, "sha256": digest})
    return sorted(rows, key=lambda row: row["path"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("record", "compare"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.manifest.resolve().is_relative_to(args.folder.resolve()):
            raise ValueError("the manifest must be outside the project folder")
        rows = snapshot(args.folder)
        if args.command == "record":
            args.manifest.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
            print(f"recorded {len(rows)} files")
            return 0
        expected = json.loads(args.manifest.read_text(encoding="utf-8"))
        old = {row["path"]: row for row in expected}
        new = {row["path"]: row for row in rows}
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"golden: {error}", file=sys.stderr)
        return 2

    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    changed = {path for path in old.keys() & new.keys() if old[path] != new[path]}
    for kind, paths in (("added", added), ("removed", removed), ("changed", changed)):
        for path in sorted(paths):
            print(f"{kind}: {path}")
    if added or removed or changed:
        return 1
    print(f"no changes in {len(rows)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
