"""Suggest a move and up to two alternatives for each prototype slot."""

import json
import sys
from operator import itemgetter
from pathlib import Path


def suggest(clips, slots, style):
    if style not in slots["style_shift"]:
        raise ValueError(f"Unknown style {style!r}")
    shift = slots["style_shift"][style]
    signature = itemgetter("hit_frame", "damage", "limb")
    used = set()
    result = {}

    for slot in slots["slots"]:
        goal = slot["target_frame"] + shift
        direction = 1 if slot.get("prefer_damage") == "low" else -1

        def rank(clip):
            distance = abs(clip["hit_frame"] - goal)
            return distance, direction * (clip["damage"] or 0), clip["id"]

        candidates = [
            clip for clip in clips
            if not clip["follow_up"]
            and all(clip[key] in allowed for key, allowed in slot["must"].items())
        ]
        candidates.sort(key=rank)
        first = next((c for c in candidates if c["id"] not in used), None)
        if first is None:
            result[slot["id"]] = []
            continue

        used.add(first["id"])
        choices = [first["id"]]
        seen = {signature(first)}
        for clip in candidates:
            key = signature(clip)
            if key not in seen:
                seen.add(key)
                choices.append(clip["id"])
                if len(choices) == 3:
                    break
        result[slot["id"]] = choices
    return result


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python suggest.py clips.json style")
    clips = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["clips"]
    slots = json.loads(Path(__file__).with_name("slots.json").read_text(encoding="utf-8"))
    try:
        print(json.dumps(suggest(clips, slots, sys.argv[2]), indent=2))
    except ValueError as error:
        sys.exit(str(error))
