"""Private, append-only pipeline run records, one JSON line per attempt.

Keep records in the ignored .checkpoints directory. Run only one writer per
character at a time, and never put credentials or file contents in records.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def _path(character, root):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", character):
        raise ValueError("invalid ledger character name")
    return root / ".checkpoints" / "ledger" / (character + ".jsonl")


def append(character, record, *, root=ROOT):
    line = json.dumps(record, sort_keys=True, allow_nan=False) + "\n"
    path = _path(character, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(line)


def read(character, *, root=ROOT):
    path = _path(character, root)
    try:
        with path.open(encoding="utf-8") as stream:
            return [json.loads(line) for line in stream]
    except FileNotFoundError:
        return []
