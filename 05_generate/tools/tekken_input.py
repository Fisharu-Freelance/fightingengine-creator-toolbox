"""Early input: a move pressed up to `input_buffer` frames (mechanics file; Tekken 8: 8) before the fighter can act comes out at once.

The engine's `input_buffer` does this after the fighter's own moves. Three cases it leaves out:
- A move with its own route to the same target with the same input is skipped. Our "1, then 3 within 3 frames = 1+3" routes did that
  to 1+3, 1+2 and f+1+2 after a jab: string_timing() in gen_fe.py now gives those routes a `when` of their own.
- Block stun went through guard_ready, a one-frame state without commands: here it leads straight to idle (needs `after_reactions`).
- Hit stun is played from the attacker's copy and never listens: idle's first frame looks back instead.
"""
import json
import os
import re

import gen_fe as G

LOOK_BACK = 2                                      # the look-back counts its own two steps too
ANY = "directions = [1, 2, 3, 4, 5, 6, 7, 8, 9]"


def look_back(block, frames):
    """A copy of an idle command that also accepts a press from before idle began."""
    head, inp = block.split("[Input]", 1)
    head = re.sub(r"(?m)^(start|end|execute) = .*$", r"\1 = 1", head)
    # only in idle itself: the engine copies idle's commands into every move, which would make the buffer longer there
    head = re.sub(r"(?m)^when = (.*)$", lambda m: "when = " + G.jdump(dict(json.loads(m.group(1)), **{"from": ["idle"]})), head)
    if "[Step " in inp:
        window = int(re.search(r"(?m)^window = (\d+)", inp).group(1))
        steps = re.search(r"(?s)\[Step 1\].*", inp).group(0).strip()
        n = len(re.findall(r"\[Step \d+\]", steps))
    else:
        window, steps, n = 0, "[Step 1]\n" + inp.strip(), 1
    return "%s[Input]\nwindow = %d\n\n%s\n\n[Step %d]\n%s" % (head, window + frames + LOOK_BACK, steps, n + 1, ANY)


def apply(folder, frames):
    p = os.path.join(folder, "internal", "rules", "16-input_buffer.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["input_buffer"] = {"frames": frames, "after_reactions": True,
                                 # rising from a crouch reads its own commands; listening there turned letting go of down into a sidestep
                                 "moves": {"movement_set_crouch_end": 0}}
    G.write(p, json.dumps(d, indent=2))
    for f in os.listdir(os.path.join(folder, "reactions")):
        p = os.path.join(folder, "reactions", f)
        if f.endswith(".festate"):
            t = open(p, encoding="utf-8").read()
            if "next = guard_ready" in t:
                G.write(p, t.replace("next = guard_ready", "next = idle"))
    p = os.path.join(folder, "commands", "idle.fecmd")
    t = open(p, encoding="utf-8").read()
    old = G.existing_command_blocks(t)
    new = [look_back(b, frames) for b in old if re.search(r"(?m)^target = p_", b) and re.search(r"(?m)^(buttons|pressed_any) = ", b)
           and not re.search(r"(?m)^(released|hold_frames) = ", b)]
    G.write(p, G.commands_text("idle", [], old + new))
    return len(new)
