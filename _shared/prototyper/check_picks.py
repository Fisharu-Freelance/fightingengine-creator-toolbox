"""Resolve a saved picker selection without writing generator inputs or projects."""

import json
import math
from pathlib import Path
import sys

from clip_index import read_json
from tune import problems


def check_source(slot, clip, tune):
    """Check original timing before overrides and report unresolved handoff data."""
    label = f"{slot} ({clip['id']})"
    timing = ("hit_frame", "hit_end", "frames")
    known = []
    for field in timing:
        value = clip.get(field)
        if value is None:
            continue
        if type(value) is not int or value < 1:
            raise ValueError(f"{label}: {field} must be a positive integer or null.")
        known.append(value)
    if known != sorted(known):
        raise ValueError(f"{label}: expected hit_frame <= hit_end <= frames in the source.")
    damage = clip.get("damage_percent")
    if damage is not None and not (type(damage) is int or
                                   type(damage) is float and math.isfinite(damage)):
        raise ValueError(f"{label}: damage_percent must be a finite number or null.")

    missing = [field for field in timing if clip.get(field) is None]
    if damage is None and "damage_percent" not in tune:
        missing.append("damage_percent")
    notes = []
    if missing:
        notes.append(f"{label}: unknown {', '.join(missing)}.")
    start = clip.get("hit_frame")
    if start is not None and tune.get("hit_frame", start) != start:
        notes.append(f"{label}: retiming required from frame {start} to {tune['hit_frame']}.")
    return notes


def resolve(work, name, notes=None, *, handoff=False):
    slots = read_json(Path(__file__).with_name("slots.json"))
    saved = read_json(work / name / "prototype.json")
    index = read_json(work / "clips.json")
    if (not isinstance(index, dict) or type(index.get("format")) is not int
            or index["format"] != 1 or not isinstance(index.get("clips"), list)):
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
    blockers = []
    for slot in slots["slots"]:
        key = slot["id"]
        pick = saved["picks"].get(key)
        if pick is None:
            continue
        clip = clips[pick["clip"]]
        issues = check_source(key, clip, pick["tune"])
        if handoff:
            source_input = clip.get("input")
            if not isinstance(source_input, str) or not source_input.strip():
                issues.append(f"{key} ({clip['id']}): unknown source input.")
            blockers.extend(issues)
        elif notes is not None:
            notes.extend(issues)
        values = {field: clip.get(field) for field in ("hit_frame", "damage_percent")}
        values.update(pick["tune"])
        rows.append({"slot": key, "clip": clip["id"], **values})
    if not rows:
        raise ValueError("Select at least one move before checking picks.")
    if handoff:
        # Format 1 has no verified join from picks to generator inputs.
        # Unknown JSON extensions cannot establish these bindings.
        blockers.extend([
            f"Handoff blocked for {len(rows)} selected slot(s). Format 1 lacks:",
            "  local motion files bound to clip IDs (recipe clips)",
            "  a compatible recipe skeleton",
            "  hit geometry (bone or boxes) and individual active windows",
            "  target input mappings for slots",
        ])
        raise ValueError("\n".join(blockers))
    return rows


if __name__ == "__main__":
    handoff = sys.argv[3:] == ["handoff"]
    notes = []
    try:
        rows = resolve(Path(sys.argv[1]), sys.argv[2], notes, handoff=handoff)
    except (OSError, ValueError) as error:
        sys.exit(str(error) if handoff else f"Static pick check failed: {error}")
    for note in notes:
        print("Move handoff:", note, file=sys.stderr)
    for row in rows:
        print(json.dumps(row, sort_keys=True))
    print(f"Static pick check passed for {len(rows)} picks. No build or editor test performed.")
