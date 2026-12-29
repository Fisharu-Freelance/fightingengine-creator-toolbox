"""Rebuild the Paul editor project from scratch: assemble (FightMan base + Paul's import) -> generate -> lint.

Runs in any Python 3.10+ (Blender's console, or the FightingEngine runtime python); needs no bpy.
    python rebuild_paul.py            (or in Blender: run this file from the Text editor / importlib)
Close nothing: the editor can stay open. Afterwards reopen Projects\\Paul\\character.fedef in the editor
(Ctrl+O, even if it is already open): the running emulator switches to the new build. It can't be stopped separately.
"""
import json, os, sys, shutil, importlib.util, io, contextlib

# Paths resolve on any machine; override with environment variables if your layout differs.
#   PIPE    the pipeline folder = two levels above this script (05_generate/tools/ -> pipeline root)
#   FE_DIR  FightingEngine install, default %LOCALAPPDATA%\Programs\FightingEngine\0.1.0 (the installer's location)
#   PAUL_IMPORT_PROJECT  editor project made by File > New Character Sheet from the Blender export
PIPE = os.environ.get("PIPE") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser(r"~\AppData\Local")),
                                              "Programs", "FightingEngine", "0.1.0")
FIGHTMAN = os.path.join(FE, "Characters", "FightMan")      # base sheet (movement, reactions, rules)
IMPORTED = os.path.join(FE, "Projects", os.environ.get("PAUL_IMPORT_PROJECT", "Character-02"))   # import of paul_retro_build_v2
OUT = os.path.join(FE, "Projects", "Paul")


ADDED_CLIPS = ["move_1649_Pl_6rp_n.json", "move_1650_Pl_6rp_y.json", 
               "../anim_moves/move_1730_Pl_s_tlprp.json", "../anim_moves/move_1740_Pl_stlkrp.json"]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build():
    asm = _load("assemble_project", os.path.join(PIPE, "05_generate", "tools", "assemble_project.py"))
    gen = _load("gen_fe", os.path.join(PIPE, "05_generate", "tools", "gen_fe.py"))
    if os.path.dirname(os.path.abspath(gen.__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(gen.__file__)))
    fair = _load("fairness", os.path.join(PIPE, "_shared", "fairness", "fairness.py"))
    rules = fair.fighter("tekken8", "paul")
    gen.DAMAGE_SCALE = rules["points"]
    floor = _load("tekken_floor", os.path.join(PIPE, "05_generate", "tools", "tekken_floor.py"))
    floor_files = floor.clip_files(os.path.join(PIPE, "02_normalize"))
    wall = _load("tekken_wall", os.path.join(PIPE, "05_generate", "tools", "tekken_wall.py"))
    bound = _load("tekken_bound", os.path.join(PIPE, "05_generate", "tools", "tekken_bound.py"))
    bound.use(json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))["air_extender"]["style"])
    tailspin = _load("tekken_tailspin", os.path.join(PIPE, "05_generate", "tools", "tekken_tailspin.py"))
    launch = _load("tekken_launch", os.path.join(PIPE, "05_generate", "tools", "tekken_launch.py"))
    turned = _load("tekken_back_turned", os.path.join(PIPE, "05_generate", "tools", "tekken_back_turned.py"))
    run = _load("tekken_run", os.path.join(PIPE, "05_generate", "tools", "tekken_run.py"))
    tackle = _load("tekken_tackle", os.path.join(PIPE, "05_generate", "tools", "tekken_tackle.py"))
    defence = _load("tekken_defence", os.path.join(PIPE, "05_generate", "tools", "tekken_defence.py"))
    reversal = defence.reversal_clips(json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8")).get("attack_reversal"))
    heat = _load("tekken_heat", os.path.join(PIPE, "05_generate", "tools", "tekken_heat.py"))
    floor_clips = sorted({v[1] for v in floor.FLOOR_HITS.values()} | set(floor.LYING_POSE.values()))
    missing = [c for c in floor.wakeup_clips() + heat.CLIPS + turned.CLIPS + run.CLIPS + tackle.CLIPS + floor_clips + [wall.SOURCE, bound.SOURCE, tailspin.SOURCE] if c not in floor_files]
    if missing:                                                         # before the old build is deleted
        raise SystemExit("wakeup clips not exported (02_normalize/tools/export_named.py): " + ", ".join(missing))
    derived = _load("derived_clips", os.path.join(PIPE, "05_generate", "tools", "derived_clips.py"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if os.path.exists(OUT):
            shutil.rmtree(OUT)
        asm.main(FIGHTMAN, IMPORTED, OUT, os.path.join(PIPE, "04_blender", "textures"))
        clips = os.path.join(PIPE, "02_normalize", "anim_throws")       # throws added after the last editor import
        _load("add_clips", os.path.join(PIPE, "05_generate", "tools", "add_clips.py")).add(
            OUT, os.path.join(PIPE, "02_normalize", "anim_test", "skeleton_grf_red_dogi.json"),
            [os.path.join(clips, f) for f in ADDED_CLIPS] + derived.shorter_pair(*(os.path.join(PIPE, "02_normalize", "anim_throws", f) for f in ("move_1794_Pl_666rp_n.json", "move_1795_Pl_666rp_y.json")), 0.5) + derived.clips(os.path.join(PIPE, "02_normalize")) + [floor_files[c] for c in floor.wakeup_clips()] + wall.clips(floor_files) + [bound.clip(floor_files), tailspin.clip(floor_files)] + [floor_files[c] for c in heat.CLIPS] + floor.floor_clips(floor_files) + turned.clips(floor_files) + run.clips(floor_files) + tackle.clips(floor_files) + [floor.kip_clip(floor_files)] + [floor_files[c] for c in reversal])
        shutil.copytree(os.path.join(PIPE, "05_generate", "audio", "paul"), os.path.join(OUT, "audio", "paul"))
        _load("extra_audio", os.path.join(PIPE, "05_generate", "tools", "extra_audio.py")).main(os.path.join(OUT, "audio", "paul"))
        gen.apply(OUT, os.path.join(PIPE, "03_spec", "character_spec.json"), ("", ""), "audio/paul",
                  os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"))
        _load("tekken_recovery", os.path.join(PIPE, "05_generate", "tools", "tekken_recovery.py")).smooth_idle(OUT)
        frames = {c: json.load(open(floor_files[c]))["frames"] for c in floor.wakeup_clips()}
        labels = floor.add_wakeups(OUT, frames)
        labels.update(floor.add_floor_hits(OUT, floor_files))
        labels.update(floor.add_kip_up(OUT))
        labels.update(turned.add(OUT, floor_files))                     # attacks and turning around with the back to the opponent
        labels.update(run.add(OUT, floor_files))                        # attacks out of a run, off the wall, jump tween
        labels.update(tackle.add(OUT, floor_files))                     # what follows the takedown (full crouch 1+2)
        labels.update(wall.add(OUT))                                    # wall splats
        labels.update(bound.add(OUT))
        labels.update(tailspin.add(OUT))
        labels.update(launch.add(OUT))                                  # each launcher's own time in the air
        _load("tekken_damage", os.path.join(PIPE, "05_generate", "tools", "tekken_damage.py")).scale(OUT, json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))["damage_scaling"], rage=True)
        labels.update(heat.apply(OUT, floor_files, json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))["heat_rules"],
                                 json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))["heat_moves"]))
        floor.neutral_guard(OUT)
        labels.update(floor.add_ledges(OUT))                            # stages with a drop
        floor.add_techs(OUT, kip_up=True)                                            # the editor's Tech menu needs them here too
        labels.update(_load("tekken_defence", os.path.join(PIPE, "05_generate", "tools", "tekken_defence.py")).apply(OUT, json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))))
        _load("tekken_input", os.path.join(PIPE, "05_generate", "tools", "tekken_input.py")).apply(OUT, json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))["input_buffer"])
        labels.update(_load("anti_air", os.path.join(PIPE, "05_generate", "tools", "anti_air.py")).apply(OUT, json.load(open(os.path.join(PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8")).get("anti_air")))
        fair.apply(OUT, rules)
        gen.jump_crush(OUT)
        _load("tekken_sounds", os.path.join(PIPE, "05_generate", "tools", "tekken_sounds.py")).apply(OUT)
        _load("portraits", os.path.join(PIPE, "05_generate", "tools", "portraits.py")).apply(OUT)
        floor.set_labels(OUT, dict(labels, tech_back="Tech in place", tech_prone_back="Tech in place (face down)"))
        errs = gen.lint(OUT, json.load(open(os.path.join(PIPE, "03_spec", "clips.json"))) + list(wall.STATES) + [bound.NAME, tailspin.NAME] + heat.CLIPS + list(floor.FLOOR_HITS) + turned.NAMES + run.NAMES + [tackle.own(c) for c in tackle.CLIPS] + [floor.KIP_UP] + reversal)
    return buf.getvalue(), len(errs)


if __name__ == "__main__" or "bpy" in globals():
    log, n = build()
    print(log)
    print("errors:", n)
