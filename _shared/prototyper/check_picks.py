"""Resolve a saved picker selection without writing generator inputs or projects."""

import json
from pathlib import Path
import sys

from clip_index import read_json
from tune import problems


def resolve(work, name):
    slots = read_json(Path(__file__).with_name("slots.json"))
    saved = read_json(work / name / "prototype.json")
    index = read_json(work / "clips.json")
    if not isinstance(index, dict) or index.get("format") != 1 or not isinstance(index.get("clips"), list):
        raise ValueError("Expected a format 1 clips.json with a clips list.")
    clips = {}
    for clip in index["clips"]:
        key = clip.get("id") if isinstance(clip, dict) else None
        if not isinstance(key, str) or not key or key in clips:
            raise ValueError(f"Invalid or duplicate clip ID {key!r}.")
        clips[key] = clip

    errors = problems(saved, index["clips"], slots)
    if errors:
        raise ValueError("\n".join(errors))
    if saved["name"] != name:
        raise ValueError(f"Saved name must match {name}.")
    rows = []
    for slot in slots["slots"]:
        key = slot["id"]
        pick = saved["picks"].get(key)
        if pick is None:
            continue
        clip = clips[pick["clip"]]
        values = {field: clip.get(field) for field in ("hit_frame", "damage_percent")}
        values.update(pick["tune"])
        rows.append({"slot": key, "clip": clip["id"], **values})
    if not rows:
        raise ValueError("Select at least one move before checking picks.")
    return rows


if __name__ == "__main__":
    try:
        rows = resolve(Path(sys.argv[1]), sys.argv[2])
    except (OSError, ValueError) as error:
        sys.exit(f"Static pick check failed: {error}")
    for row in rows:
        print(json.dumps(row, sort_keys=True))
    print(f"Static pick check passed for {len(rows)} picks. No build or editor test performed.")
