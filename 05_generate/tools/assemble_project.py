"""Build an editor project for a new fighter: FightMan's sheet (reactions, movement, rules, round flow,
retargeted motion libraries) wearing the new character's model, ready for gen_fe.py apply --own-model.

    python assemble_project.py <FightMan folder> <editor-imported character folder> <output folder> [<baked textures folder>]

The imported folder is what the editor's New Character Sheet makes from a Blender pack (fighter.json with
its clips, textures, pose-*.fepose). Its registration (humanoid roles, A/T reference clip) comes from
the pack's registration.json, which sits next to the imported model's source (import-report.json says where).

FightMan states that play clips from FightMan's own model cannot exist on another model; they are
dropped (the forge throw victim set, hand_check) or rebound (sidesteps) — see OWN_CLIP_FIXES.
"""
import json
import os
import re
import shutil
import sys

DROP_STATES = ["forge_taken_finish", "forge_taken_right", "forge_taken_left", "forge_taken_front",
               "forge_taken_rear", "forge_stagger", "hand_check"]
# FightMan state -> (clip in the new model, frames)
# FightMan movement states that play Paul's own clip: state -> (clip, frames or None to keep FightMan's length)
# (sSIDEL00Rv / sSIDER00Rv are the sidesteps of a back-turned Paul). Pl_jump_* and sRUN__loop: derived_clips.py
REBIND = {"sidestep_left": ("sSTEP_01L", 41), "sidestep_right": ("sSTEP_01R", 41),
          "movement_set_walk_forward_start": ("sWALK_00F", 20), "movement_set_walk_forward": ("sWALK_00FLp", 36),
          "movement_set_walk_forward_stop": ("Pl_sKAM00_", 11),
          "movement_set_walk_back_start": ("sWALK_00B", 22), "movement_set_walk_back": ("sWALK_00BLp", 42),
          "movement_set_walk_back_stop": ("Pl_sKAM00_", 11),
          "movement_set_jump": ("Pl_jump_prep", 8), "movement_set_jump_air": ("Pl_jump_air", 31),
          "movement_set_jump_forward_air": ("Pl_jump_airF", 31), "movement_set_jump_back_air": ("Pl_jump_airB", 31),
          "movement_set_jump_land": ("Pl_jump_land", 11),
          "movement_set_crouch_start": ("Pl_st2cr00_", 10), "movement_set_crouch": ("Pl_cKAM00_", 60),
          "movement_set_crouch_end": ("Pl_cr2st00_", 10), "movement_set_crouch_end_forward": ("Pl_cr2st00_", 10),
          "movement_set_crouch_end_back": ("Pl_cr2st00_", 10),
          "movement_set_sidewalk_left_start": ("sWALK_00L", 32), "movement_set_sidewalk_left": ("sWALK_01L", 36),
          "movement_set_sidewalk_left_stop": ("sWALK_02L", 15),
          "movement_set_sidewalk_right_start": ("sWALK_00R", 32), "movement_set_sidewalk_right": ("sWALK_01R", 36),
          "movement_set_sidewalk_right_stop": ("sWALK_02R", 15),
          "movement_set_run_start": ("sRUN__00F", 32), "movement_set_run": ("sRUN__loop", 34),
          "movement_set_run_stop": ("sRUN__STOP_R", 25), "movement_set_run_stop_l": ("sRUN__STOP_L", 25),
          "movement_set_dash_forward": ("Pl_sDASHF", 30), "movement_set_dash_back": ("sDASH_00B", 35)}
MODEL_FILES = ("fighter.json",)
# clips that exist only inside FightMan's own model and are referenced from his rules
FIGHTMAN_ONLY_CLIPS = {"rise_up_hand_post", "wall_supine_impact", "wall_fall_impact"}
SKIP_FROM_FIGHTMAN = {"fighter.json", "textures", "blaze.json", "portraits", "character.json"}

# Tekken renders hair, lashes and frayed cloth as cutouts at 0.3333; alpha blending sorts badly and looks see-through
CUTOUT = re.compile(r"_(har|fah)_|eyelash|eyebrow|bandage")
CUTOUT_AT = 0.3333


def registration(report):
    """The pack's registration.json. The report holds the path of the day of the import; the project may have moved since."""
    pack = os.path.dirname(report["source_model"].replace("\\", "/"))
    if not os.path.isfile(os.path.join(pack, "registration.json")) and "/04_blender/" in pack:
        pack = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "04_blender", pack.split("/04_blender/", 1)[1])
    return json.load(open(os.path.join(pack, "registration.json"), encoding="utf-8"))


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, d):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=2)


def root_scale(fighter_json):
    """Uniform scale of the model's root node (reads only the start of a large fighter.json)."""
    with open(fighter_json, encoding="utf-8") as f:
        head = f.read(4096)
    m = re.search(r'"scale"\s*:\s*\[\s*([-0-9.eE]+)', head)
    return float(m.group(1)) if m else 1.0


def fix_materials(out, baked):
    """Cutout materials, and the current bake of each material's base texture, without a Blender re-export.
    baked = folder with bake_textures.py output (T_FE_<material>_base.png), or None."""
    fj = os.path.join(out, "fighter.json")
    text = open(fj, encoding="utf-8").read()          # ~90 MB: only the materials list is parsed and replaced
    at = re.search(r'"materials"\s*:\s*(?=\[)', text).end()
    mats, end = json.JSONDecoder().raw_decode(text, at)
    done = []
    for m in mats:
        src = os.path.join(baked or "", m["name"].replace("MI_CH_", "T_FE_") + "_base.png")
        if baked and m["texture"] and os.path.exists(src):
            normal = src.replace("_base.png", "_normal.png")
            if os.path.exists(normal):                          # the engine's character look draws no normal maps: paint the folds and muscles in
                sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "04_blender", "tools"))
                import paint_detail
                paint_detail.paint(src, normal, 0.45 if "skin" in m["name"] else 0.8).save(os.path.join(out, m["texture"]))
            else:
                shutil.copy2(src, os.path.join(out, m["texture"]))
        if CUTOUT.search(m["name"]):
            m.update(alpha_mode="MASK", alpha_cutoff=CUTOUT_AT)
            done.append(m["name"])
    with open(fj, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:at] + json.dumps(mats, separators=(",", ":")) + text[end:])
    print("cutout materials:", len(done))


def main(fightman, imported, out, baked=None):
    if os.path.exists(out):
        raise SystemExit("output exists: " + out)
    os.makedirs(out)
    # 1. FightMan sheet content
    for name in os.listdir(fightman):
        if name in SKIP_FROM_FIGHTMAN or name.endswith(".bak"):
            continue
        src, dst = os.path.join(fightman, name), os.path.join(out, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    # 2. the new model
    for name in os.listdir(imported):
        src = os.path.join(imported, name)
        if name in MODEL_FILES or name.startswith("pose-") or name == "textures":
            (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(out, name))
    fix_materials(out, baked)
    report = load(os.path.join(imported, "import-report.json"))
    cj = load(os.path.join(imported, "character.json"))
    cj.update({"id": cj.get("name", "Fighter"), "combat": "character.fedef", "character": "fighter.json"})
    cj.pop("forms", None)
    save(os.path.join(out, "character.json"), cj)
    reg = registration(report)
    # 3. character.fedef: root bone of the new model
    fedef = os.path.join(out, "character.fedef")
    t = open(fedef, encoding="utf-8").read()
    root = re.search(r"(?m)^root_bone\s*=\s*(\S+)", open(os.path.join(imported, "character.fedef"), encoding="utf-8").read())
    t = re.sub(r"(?m)^root_bone\s*=.*$", "root_bone = %s" % (root.group(1) if root else "Root"), t)
    open(fedef, "w", encoding="utf-8", newline="\n").write(t)
    # 4. humanoid + retarget reference from the registration
    rules = os.path.join(out, "internal", "rules")
    save(os.path.join(rules, "15-humanoid.ferules"),
         {"format": "fightingengine.rules", "version": 1, "data": {"humanoid": reg["body"]["roles"]}})
    save(os.path.join(rules, "25-retarget_reference.ferules"),
         {"format": "fightingengine.rules", "version": 1, "data": {"retarget_reference": reg["retarget_reference"]}})
    info = os.path.join(rules, "01-_info.ferules")
    if os.path.exists(info):
        d = load(info)
        d["data"]["_info"].update({"name": cj["name"], "displayname": cj["name"],
                                   "author": "FightingEngine Character Creation Pipeline (base: FightMan by UMIN, Hanmin)"})
        save(info, d)
    # 5. no FightMan forms
    cr = os.path.join(out, "internal", "character.ferules")
    d = load(cr)
    if d.get("files", {}).pop("forms", None):
        os.remove(os.path.join(rules, "12-forms.ferules"))
    save(cr, d)
    # 6. drop FightMan-model-only states
    for lst, sub in (("character.festate", None), ("character.fecmd", None)):
        p = os.path.join(out, lst)
        lines = open(p, encoding="utf-8").read().splitlines()
        keep, n = [], 0
        for ln in lines:
            m = re.match(r"^state_\d+\s*=\s*(\S+)", ln)
            if m:
                if os.path.splitext(os.path.basename(m.group(1)))[0] in DROP_STATES:
                    try:
                        os.remove(os.path.join(out, m.group(1)))
                    except FileNotFoundError:
                        pass
                    continue
                n += 1
                ln = "state_%d = %s" % (n, m.group(1))
            keep.append(ln)
        open(p, "w", encoding="utf-8", newline="\n").write("\n".join(keep) + "\n")
    fa = os.path.join(out, "character.feanim")
    t = open(fa, encoding="utf-8").read()
    for s in DROP_STATES:
        t = re.sub(r"(?ms)^\[State %s\]\n.*?(?=^\[State |\Z)" % re.escape(s), "", t)
    for s, (clip, nfr) in REBIND.items():
        # own-model clip: drop FightMan's motion_library line along with his clip
        t = re.sub(r"(?m)(^\[State %s\]\n)(?:motion_library = \S+\n)?clip = \S+" % re.escape(s), r'\1clip = "%s"' % clip, t)
        sp = os.path.join(out, "states", s + ".festate")
        if nfr and os.path.exists(sp):
            st = open(sp, encoding="utf-8").read()
            open(sp, "w", encoding="utf-8", newline="\n").write(
                re.sub(r"(?m)^airborne\.landing_from = \d+", "airborne.landing_from = %d" % (nfr - 1),
                       re.sub(r"(?m)^frames = \d+", "frames = %d" % nfr, st, count=1)))
    open(fa, "w", encoding="utf-8", newline="\n").write(t)
    rx = os.path.join(rules, "23-reactions.ferules")
    d = load(rx)
    for k in [k for k, v in d["data"]["reactions"].items() if v in DROP_STATES or k in DROP_STATES]:
        del d["data"]["reactions"][k]
    save(rx, d)
    re_ = os.path.join(rules, "27-round_end.ferules")
    d = load(re_)
    ko = d["data"]["round_end"].get("ko_from", {})
    for k in [k for k in ko if k in DROP_STATES]:
        del ko[k]
    save(re_, d)
    for f in ("character.festate", "character.fecmd", "character.feanim"):
        ip = os.path.join(out, "internal", f)
        if os.path.exists(ip):
            d = load(ip)
            mv = d.get("data", {}).get("moves", {})
            for k in [k for k in mv if k in DROP_STATES]:
                del mv[k]
            save(ip, d)
    # actor callbacks that layer FightMan-only clips (palm contact, wall impacts) onto the body
    ac = os.path.join(rules, "03-actor_callbacks.ferules")
    if os.path.exists(ac):
        d = load(ac)
        for cb in d["data"].get("actor_callbacks", []):
            seq = []
            for op in cb.get("sequence", []):
                ev = op.get("event")
                if ev and isinstance(ev.get("animation_layer"), dict) and ev["animation_layer"].get("clip") in FIGHTMAN_ONLY_CLIPS:
                    ev.pop("animation_layer")
                    if set(ev) <= {"when"}:
                        continue
                seq.append(op)
            cb["sequence"] = seq
        save(ac, d)
    # bone-local offsets in FightMan's rules are in FightMan's units (his Root is scaled 0.01: centimetres).
    # Convert them to the new model's bone units, or floor support lifts the fighter metres into the air.
    fm_root = root_scale(os.path.join(fightman, "fighter.json"))
    new_root = root_scale(os.path.join(out, "fighter.json"))
    k = fm_root / new_root
    fsp = os.path.join(rules, "11-floor_support_points.ferules")
    if os.path.exists(fsp):
        d = load(fsp)
        for pt in d["data"].get("floor_support_points", []):
            pt["offset"] = [round(v * k, 6) for v in pt["offset"]]
        save(fsp, d)
    col = os.path.join(rules, "05-colliders.ferules")
    d = load(col)
    for c in d["data"].get("colliders", []):
        for key in ("a", "b"):
            if key in c:
                c[key] = [round(v * k, 6) for v in c[key]]
    save(col, d)
    print("bone-unit scale FightMan -> new model: %.5f" % k)
    # leftover references to dropped states anywhere in the sheet
    left = []
    for dp, _, fs in os.walk(out):
        for f in fs:
            if f.endswith((".festate", ".fecmd", ".feanim", ".ferules")):
                txt = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
                for s in DROP_STATES:
                    if re.search(r"\b%s\b" % s, txt):
                        left.append((os.path.relpath(os.path.join(dp, f), out), s))
    print("assembled", out, "| leftover refs:", left[:20])
    return left


if __name__ == "__main__":
    main(*sys.argv[1:5])
