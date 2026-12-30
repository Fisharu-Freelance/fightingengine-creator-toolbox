"""Check Jessica's slot inventory and optional local sources.csv without media."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PLACEHOLDERS = {"", "unknown", "null", "tbd", "n/a", "none", "pending", "todo", "-", "?"}
FIELDS = ("target,status,source,author,original,source_sha256,license,evidence,"
          "reviewed_on,reviewer,rights,changes,target_sha256").split(",")
SLOTS = {
    "motion": "idle walk_forward walk_back run jump_start jump_air jump_land roll_forward roll_back",
    "audio": ("voice_light voice_heavy voice_rush voice_super voice_hurt voice_hurt_heavy "
              "voice_ko voice_win swing_light swing_heavy hit_light hit_heavy"),
}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def check(ledger, require_reviewed=None):
    manifest = json.loads((HERE / "assets.json").read_text(encoding="utf-8"),
                          object_pairs_hook=unique)
    if not isinstance(manifest, dict) or manifest.keys() != SLOTS.keys():
        raise ValueError("expected motion and audio")
    targets = set()
    for folder, suffix in (("motion", ".json"), ("audio", ".wav")):
        entries = manifest[folder]
        if not isinstance(entries, dict) or set(entries) != {s + suffix for s in SLOTS[folder].split()}:
            raise ValueError(f"unexpected or missing {folder} targets")
        for name, hint in entries.items():
            if not (folder == "motion" and hint is None) and not (isinstance(hint, str) and hint.strip()):
                raise ValueError(f"bad candidate or description for {name}")
            targets.add(f"{folder}/{name}")

    reviewed = 0
    unresolved = {}
    with ledger.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != FIELDS:
            raise ValueError("wrong sources.csv header")
        for row in rows:
            target = row["target"]
            if None in row or None in row.values() or target not in targets:
                raise ValueError(f"malformed, duplicate or unexpected target at line {rows.line_num}")
            targets.remove(target)
            if row["status"] in ("pending", "rejected"):
                unresolved[target] = row["status"]
                continue
            if row["status"] != "reviewed" or row["license"] not in ("CC0-1.0", "public-domain"):
                raise ValueError(f"bad status or license for {target}")
            missing = [key for key, value in row.items()
                       if value.strip().lower() in PLACEHOLDERS]
            if missing:
                raise ValueError(f"incomplete review for {target}: {', '.join(missing)}")
            date.fromisoformat(row["reviewed_on"])
            for key in ("source_sha256", "target_sha256"):
                if not re.fullmatch("[0-9a-f]{64}", row[key]):
                    raise ValueError(f"bad {key} for {target}")
            reviewed += 1
    print(f"Format OK. {reviewed} reviewed rows, {len(targets)} slots without records. No rights verified.")
    if require_reviewed:
        unresolved.update(dict.fromkeys(targets, "missing record"))
        gaps = sorted(target for target in unresolved
                      if require_reviewed == "all" or target.startswith(require_reviewed + "/"))
        for target in gaps:
            print(f"{target}: {unresolved[target]}")
        return not gaps
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", nargs="?", type=Path, default=HERE / "sources.csv")
    parser.add_argument("--require-reviewed", choices=(*SLOTS, "all"),
                        help="fail if any selected slot lacks a reviewed row")
    args = parser.parse_args()
    try:
        if not check(args.ledger, args.require_reviewed):
            raise SystemExit(1)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))
