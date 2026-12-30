"""Build a clip index from one or more source descriptions."""
import argparse
import json
import re
import sys


ARM_BONES = {"Hand", "LowerArm", "UpperArm"}
LEG_BONES = {"Foot", "LowerLeg", "UpperLeg"}


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def limb_for(state):
    segment = state["hits"][0]["segments"][0]
    bone = segment["bone"]
    if bone.startswith("L_") or bone.startswith("R_"):
        bone = bone[2:]
    if bone in ARM_BONES:
        return "arm"
    if bone in LEG_BONES:
        return "leg"
    return "body"


def follow_up(name):
    match = re.search(r"\((\d+)/(\d+)\)$", name)
    return bool(match and int(match.group(1)) >= 2)


def make_clip(source, spec, key, state):
    hits = state["hits"]
    first_active = hits[0]["active"]
    last_active = hits[-1]["active"]
    name = state.get("label")
    section = source.get("sections", {}).get(state.get("section"), {})
    level = state.get("level")
    return {
        "id": "%s/%s" % (source["character"], key),
        "character": source["character"],
        "game": source["game"],
        "source": source["source"],
        "licence": source["licence"],
        "publish": source["publish"],
        "name": name,
        "section": state.get("section"),
        "frames": state.get("frames"),
        "level": level,
        "reaction": state.get("reaction"),
        "damage": state.get("damage"),
        "input": state.get("wavu", {}).get("input"),
        "hit_frame": first_active[0],
        "hit_end": last_active[1],
        "damage_percent": (round(state["damage"] / source["health"] * 100, 1)
                           if state.get("damage") is not None and source.get("health") is not None
                           else None),
        "limb": limb_for(state),
        "position": section.get("position", "stand"),
        "kind": "throw" if level == "throw" else section.get("kind", "other"),
        "launches": state.get("reaction") in {"launch", "upper_launch"},
        "follow_up": follow_up(name or ""),
        "picture": "pictures/%s/%s.webp" % (source["character"], key),
    }


def build(paths):
    clips = []
    seen = set()
    for path in paths:
        try:
            source = read_json(path)
            if "spec" not in source:
                fail("%s: missing key spec" % path)
            spec = read_json(source["spec"])
        except FileNotFoundError as error:
            fail("missing file: %s" % error.filename)
        except (OSError, json.JSONDecodeError, KeyError) as error:
            fail("%s: %s" % (path, error))
        for key, state in spec.get("states", {}).items():
            if not state.get("hits"):
                continue
            clip = make_clip(source, spec, key, state)
            if clip["id"] in seen:
                fail("duplicate clip id: %s" % clip["id"])
            seen.add(clip["id"])
            clips.append(clip)
    clips.sort(key=lambda clip: (clip["hit_frame"], clip["id"]))
    return {"format": 1, "clips": clips}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", nargs="+")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args(argv)
    result = build(args.sources)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print("%d clips written to %s" % (len(result["clips"]), args.output))


if __name__ == "__main__":
    main()
