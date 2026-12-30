"""Run one trusted local import command with a content-verified checkpoint."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


class StageError(ValueError):
    pass


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def snapshot(paths, excluded=()):
    """Hash names and bytes in stable order, retaining only aggregate metadata."""
    entries = []
    size = 0

    def visit(path):
        nonlocal size
        if path in excluded:
            return
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise StageError("linked path")
        if path.is_dir():
            entries.append((str(path), "directory"))
            for child in sorted(path.iterdir(), key=str):
                visit(child)
        elif path.is_file():
            h = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(block)
                    size += len(block)
            entries.append((str(path), h.hexdigest()))
        else:
            raise StageError("missing or unsupported path")

    for path in paths:
        visit(path)
    return {"sha256": digest(entries), "bytes": size, "entries": len(entries)}


def save(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        json.dump(record, tmp, sort_keys=True, indent=2)
    os.replace(tmp.name, path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["extract", "normalize", "spec"])
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, action="append", required=True)
    parser.add_argument("--force", action="store_true")
    argv = sys.argv[1:] if argv is None else argv
    if "--" not in argv or argv[-1] == "--":
        parser.error("supply -- COMMAND [ARG ...]")
    split = argv.index("--")
    args = parser.parse_args(argv[:split])
    command = argv[split + 1:]
    state = Path(".checkpoints").absolute() / (args.stage + ".json")
    inputs = [Path(os.path.abspath(p)) for p in args.input]
    outputs = [Path(os.path.abspath(p)) for p in args.output]
    if any(p in state.parents or state.parent in p.parents
           for p in inputs + outputs):
        parser.error("keep checkpoints outside all declared paths")
    if any(i == o or o in i.parents for i in inputs for o in outputs):
        parser.error("an output cannot contain or replace an input")

    record = {"version": 1, "stage": args.stage, "command_sha256": digest(command)}
    phase = "inputs"
    try:
        record["inputs"] = snapshot(inputs, outputs)
        if not args.force and state.is_file():
            try:
                old = json.loads(state.read_text(encoding="utf-8"))
                if old == dict(record, status="complete", outputs=snapshot(outputs)):
                    print(args.stage, "verified, skipping")
                    return 0
            except (ValueError, OSError):
                pass  # An unreadable checkpoint or output cannot prove completion.

        save(state, dict(record, status="running"))
        phase = "command"
        code = subprocess.run(command).returncode
        if code:
            record["exit_code"] = code
            raise StageError("nonzero exit")
        phase = "outputs"
        record["outputs"] = snapshot(outputs)
        phase = "input recheck"
        if snapshot(inputs, outputs) != record["inputs"]:
            raise StageError("inputs changed")
    except (OSError, ValueError, KeyboardInterrupt) as error:
        reason = str(error) if isinstance(error, StageError) else type(error).__name__
        save(state, dict(record, status="failed", phase=phase, reason=reason))
        print(args.stage, "failed during", phase, reason, file=sys.stderr)
        return 1
    save(state, dict(record, status="complete"))
    print(args.stage, "complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
