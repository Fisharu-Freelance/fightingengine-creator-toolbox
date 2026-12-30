"""Advisory move warnings and validation for saved prototypes."""

import re


RANGES = {
    "hit_frame": (1, 120, (int,)),
    "damage_percent": (0, 100, (int, float)),
    "reach": (0.5, 1.5, (int, float)),
    "on_block": (-40, 20, (int,)),
}


def warnings(slot, clip, tune):
    """Report each slot limit exceeded after applying overrides."""
    hints = []
    limits = slot.get("warn", {})
    frame = tune.get("hit_frame", clip.get("hit_frame"))
    minimum = limits.get("hit_frame_min")
    if frame is not None and minimum is not None and frame < minimum:
        hints.append(f"Hits on frame {frame}. Aim for frame {minimum} or later.")
    damage = tune.get("damage_percent", clip.get("damage_percent"))
    maximum = limits.get("damage_percent_max")
    if damage is not None and maximum is not None and damage > maximum:
        hints.append(f"Deals {damage}% damage. Aim for {maximum}% or less.")
    return hints


def problems(prototype, clips, slots):
    """Return save errors for a prototype, keeping balance hints separate."""
    if not isinstance(prototype, dict):
        return ["The prototype must be an object."]

    errors = []
    if type(prototype.get("format")) is not int or prototype["format"] != 1:
        errors.append("The prototype format must be 1.")
    name = prototype.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", name):
        errors.append("Start the name with a lowercase letter. Use up to 40 lowercase letters, digits or underscores.")
    if prototype.get("style") not in ("rushdown", "grappler", "long_range", "all_round"):
        errors.append("Unknown play style.")
    if prototype.get("weight") not in ("light", "normal", "heavy"):
        errors.append("Unknown weight.")
    picks = prototype.get("picks")
    if not isinstance(picks, dict):
        return errors + ["Picks must be an object."]

    slot_ids = {slot["id"] for slot in slots["slots"]}
    clip_ids = {clip["id"] for clip in clips}
    for slot_id, pick in picks.items():
        if slot_id not in slot_ids:
            errors.append(f"Unknown slot {slot_id}.")
        if pick is None:
            continue
        if not isinstance(pick, dict):
            errors.append(f"{slot_id} must contain a pick or null.")
            continue
        clip_id = pick.get("clip")
        if not isinstance(clip_id, str) or clip_id not in clip_ids:
            errors.append(f"{slot_id} needs a known clip ID.")
        if not isinstance(pick.get("suggested"), bool):
            errors.append(f"{slot_id}.suggested must be true or false.")
        tune = pick.get("tune")
        if not isinstance(tune, dict):
            errors.append(f"{slot_id}.tune must be an object.")
            continue
        for key, value in tune.items():
            if key not in RANGES:
                errors.append(f"Unknown tuning key {slot_id}.tune.{key}.")
                continue
            low, high, types = RANGES[key]
            if type(value) not in types or not low <= value <= high:
                kind = "whole number" if types == (int,) else "number"
                errors.append(f"{slot_id}.{key} must be a {kind} from {low} to {high}.")
    return errors