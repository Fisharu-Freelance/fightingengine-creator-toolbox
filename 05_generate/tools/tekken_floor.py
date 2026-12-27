"""Floor recovery both sides of a Tekken-style match need, for sheets that keep FightMan's lying states.

    add_techs(folder)     in-place tech, plus techs the editor's Opponent settings > Tech menu can use

The menu (editor/python/creator/practice_dummy_tech) offers a direction only when a lying state of the OPEN character
has a branch whose target contains "tech", ends in _back/_forward/_left/_right and needs a direction, no button. FightMan's
own left/right techs use buttons, so they are greyed out. The opponent then plays the same-named state of its own
sheet, so both sheets need these states: rebuild_paul.py and build_dummy.py both call add_techs().
"""
import os
import re

import gen_fe as G

TECH_WINDOW = 8                        # FightMan's own tech window after landing
FACE_UP = ["air_land", "down", "down_head", "down_after_air"]
FACE_DOWN = ["down_prone", "down_prone_feet"]
INVINCIBLE = 18                        # as FightMan's tech_left/right: a late hit can still catch the tech


def put_state(folder, sub, name, text):
    rel = "%s/%s.festate" % (sub, name)
    G.write(os.path.join(folder, rel), text)
    G.add_to_files_list(os.path.join(folder, "character.festate"), [rel])


def put_clip(folder, name, block):
    p = os.path.join(folder, "character.feanim")
    t = re.sub(r"(?ms)^\[State %s\]\n.*?(?=^\[State |\Z)" % re.escape(name), "", open(p, encoding="utf-8").read())
    G.write(p, t.rstrip() + "\n\n[State %s]\n%s\n" % (name, block.strip()))


def clip_block(folder, name):
    t = open(os.path.join(folder, "character.feanim"), encoding="utf-8").read()
    return re.search(r"(?ms)^\[State %s\]\n(.*?)(?=^\[State |\Z)" % re.escape(name), t).group(1)


def edit_commands(folder, state, first=(), last=(), drop=lambda block: False):
    """Put routes before / after a state's own ones and renumber."""
    rel = "commands/%s.fecmd" % state
    p = os.path.join(folder, rel)
    text = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    old = [b for b in G.existing_command_blocks(text) if not drop(b)]
    G.write(p, G.commands_text(state, [], list(first) + old + list(last)))
    G.add_to_files_list(os.path.join(folder, "character.fecmd"), [rel])


def route(target, start, end, inp, when=None, execute=1):
    L = ["[Command 0]", "target = %s" % target, "start = %d" % start, "end = %d" % end, "execute = %d" % execute]
    if when:
        L.append("when = " + G.jdump(when))
    L += ["", "[Input]"]
    if "step" in inp:
        L += ["", "[Step 1]"]
        inp = inp["step"]
    return "\n".join(L + ["%s = %s" % (k, G._val(v)) for k, v in inp.items()])


def copy_as_tech(folder, src, name):
    t = open(os.path.join(folder, "states", src + ".festate"), encoding="utf-8").read()
    t = t.replace("[State %s]" % src, "[State %s]" % name, 1)
    t = re.sub(r"(?m)^(hurtable = .*)$", r'\1' + '\nbody_marks = [{"frames":[1,%d],"invincible":true,"throwable":false}]' % INVINCIBLE, t, count=1)
    put_state(folder, "states", name, t)
    put_clip(folder, name, clip_block(folder, src))


def add_techs(folder):
    copy_as_tech(folder, "rise_center", "tech_back")              # "Tech back" in the menu = tech in place
    copy_as_tech(folder, "prone_to_head", "tech_prone_back")
    w = TECH_WINDOW
    for s in FACE_UP:
        edit_commands(folder, s, first=[route("tech_back", 1, w, {"directions": [8]})],
                      last=[route("tech_left", 1, w, {"directions": [4]}), route("tech_right", 1, w, {"directions": [4]})])
    for s in FACE_DOWN:                                           # [4] rows only exist for the menu where roll_back is first
        edit_commands(folder, s, first=[route("tech_prone_back", 1, w, {"directions": [8]}), route("tech_forward", 1, w, {"directions": [3, 6, 9]}),
                                        route("tech_left", 1, w, {"directions": [7]}), route("tech_right", 1, w, {"directions": [1]})])
