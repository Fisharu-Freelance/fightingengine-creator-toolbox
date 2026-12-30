"""Stage "Dojo": a hall with a breakable wall, a veranda, then a breakable railing and a drop to a garden.

    <FightingEngine python> build_dojo.py        textures -> Blender scene -> FightingEngine stage, under a minute
    Output: 07_test/stages/dojo.blend and 07_test/stages/Dojo/stage.json (open that in the editor's Stage window)

The layout follows Howard Estate from Tekken 7 (walls, then a ledge to a garden); every model and picture is our own.
Numbers to change are at the top. How breakable walls work: _shared/cross_game_rules.md, "Walls that break".
"""
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "07_test", "stages")
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0")
STAGE = "Dojo"
# metres; the fight starts at x = 0 and the breakable side is +x
LEFT, HALF = -7.0, 4.5                             # solid back wall, half the hall's depth: the size of the other stages
# name, x, strength (100 = one hit, 200 = a hard wall: two hits). Any number of walls; the last one is the railing
BREAKS = [("break_1", 7.0, 100), ("rail", 9.8, 100)]
END, GARDEN_HALF, DROP = 17.7, 6.0, 1.2            # garden: far end, half its depth, how much lower it lies
HEIGHT, RAIL = 3.0, 0.9
BREAK_DAMAGE = 4                                   # health lost by going through, once per wall and round (Tekken 8 has 8 of 100: too much, user)
START = 0.75


# ---------------------------------------------------------------- pictures and sound
def textures(folder):
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(7)

    def grain(im, amount):
        noise = Image.effect_noise(im.size, amount).convert("L")
        return Image.blend(im, Image.merge("RGB", (noise,) * 3), 0.10)

    def new(c, s=1024):
        im = Image.new("RGB", (s, s), c)
        return im, ImageDraw.Draw(im)
    im, d = new((168, 160, 108))                      # tatami: two mats per tile
    for y in range(0, 1024, 6):
        d.line([(0, y), (1024, y)], fill=(156, 148, 97), width=2)
    for x in (0, 512, 1024):
        d.rectangle([x - 18, 0, x + 18, 1024], fill=(38, 46, 40))
    grain(im, 40).save(os.path.join(folder, "tatami.png"))
    im, d = new((104, 66, 40))                        # planks
    for i in range(8):
        k = rnd.randint(-12, 12)
        d.rectangle([0, i * 128, 1024, i * 128 + 124], fill=(104 + k, 66 + k, 40 + k))
        for _ in range(14):
            y = i * 128 + rnd.randint(4, 120)
            d.line([(0, y), (1024, y + rnd.randint(-5, 5))], fill=(88 + k, 54 + k, 32 + k), width=2)
        d.line([(0, i * 128 + 126), (1024, i * 128 + 126)], fill=(40, 24, 15), width=4)
    grain(im, 40).save(os.path.join(folder, "wood.png"))
    im, d = new((206, 190, 150))                      # side walls: gold panels with pines, dark timber
    for _ in range(26):
        x, y, r = rnd.randint(0, 1024), rnd.randint(120, 620), rnd.randint(40, 110)
        d.ellipse([x - 2 * r, y - r // 2, x + 2 * r, y + r // 2], fill=(222, 200, 140))
    for x0 in (180, 700):
        d.line([(x0, 860), (x0 + 60, 560), (x0 + 20, 330)], fill=(62, 42, 30), width=26)
        for dx, dy, r in ((-90, 380, 90), (70, 310, 100), (150, 480, 80), (-40, 520, 70)):
            d.ellipse([x0 + dx - r, dy - r // 2, x0 + dx + r, dy + r // 2], fill=(44, 78, 52))
    d.rectangle([0, 0, 1024, 80], fill=(48, 28, 20))
    d.rectangle([0, 860, 1024, 1024], fill=(58, 34, 24))
    for x in (0, 512, 1024):
        d.rectangle([x - 24, 0, x + 24, 1024], fill=(48, 28, 20))
    grain(im, 30).save(os.path.join(folder, "panel.png"))

    def shoji(name, paper, cross):
        im, d = new(paper)
        for i in range(9):
            d.rectangle([i * 128 - 7, 0, i * 128 + 7, 1024], fill=(70, 42, 28))
            d.rectangle([0, i * 128 - 5, 1024, i * 128 + 5], fill=(70, 42, 28))
        d.rectangle([0, 800, 1024, 1024], fill=(84, 50, 32))
        if cross:                                     # the hard wall: heavier, with cross beams
            for a, b in (((0, 0), (1024, 800)), ((0, 800), (1024, 0))):
                d.line([a, b], fill=(52, 30, 20), width=54)
        grain(im, 25).save(os.path.join(folder, name))
    shoji("shoji.png", (236, 228, 204), False)
    shoji("shoji_hard.png", (196, 160, 112), True)
    im, d = new((74, 92, 58))                         # garden: moss, gravel path, petals
    d.rectangle([0, 300, 1024, 724], fill=(150, 146, 136))
    for y in range(312, 724, 18):
        d.line([(0, y), (1024, y)], fill=(134, 130, 121), width=4)
    for _ in range(420):
        x, y = rnd.randint(0, 1024), rnd.randint(0, 1024)
        d.ellipse([x, y, x + 9, y + 6], fill=(236, 172, 190))
    grain(im, 60).save(os.path.join(folder, "garden.png"))
    im = Image.new("RGB", (1024, 512))                # evening sky with hills
    d = ImageDraw.Draw(im)
    for y in range(512):
        k = y / 511
        d.line([(0, y), (1024, y)], fill=(int(38 + 190 * k), int(34 + 96 * k), int(78 + 34 * k)))
    d.polygon([(0, 512)] + [(x, 420 + 40 * math.cos(x / 1024 * 2 * math.pi * 3) + 16 * math.cos(x / 1024 * 2 * math.pi * 7)) for x in range(0, 1025, 16)] + [(1024, 512)],
              fill=(44, 34, 58))
    im.save(os.path.join(folder, "sky.png"))
    im = Image.new("RGBA", (512, 512), (226, 150, 172, 0))    # cherry tree
    d = ImageDraw.Draw(im)
    d.line([(256, 512), (244, 330), (280, 220)], fill=(58, 40, 36, 255), width=34)
    for _ in range(420):
        a, r = rnd.uniform(0, 2 * math.pi), 190 * math.sqrt(rnd.random())
        x, y, s = 256 + r * math.cos(a), 190 + 0.8 * r * math.sin(a), rnd.randint(10, 24)
        k = rnd.randint(-22, 18)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(230 + k, 158 + k, 180 + k, 255))
    im.save(os.path.join(folder, "tree.png"))


def crash(path):
    """Splintering wood: a few cracks over a short burst of noise."""
    rnd, rate = random.Random(3), 44100
    n = int(0.9 * rate)
    hits = [(0.0, 1.0), (0.03, 0.8), (0.09, 0.6), (0.17, 0.5), (0.28, 0.35), (0.40, 0.25)]
    out, low = [], 0.0
    for i in range(n):
        t = i / rate
        v = sum(k * math.exp(-(t - s) * 38) for s, k in hits if t >= s)
        low += 0.35 * (rnd.uniform(-1, 1) - low)
        out.append(max(-1, min(1, v * (1.3 * low + 0.35 * math.sin(2 * math.pi * 95 * t)))))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(24000 * v)) for v in out))


def script(parts):
    """Hides a wall's picture once somebody is behind it, and shows it again when a round starts (the engine puts the wall back)."""
    L = ["# Breakable walls: written by build_dojo.py", "var back = 0", "var top1 = 0", "var top2 = 0"]
    L += ["var %s%d = 0" % (v, i) for i in range(len(BREAKS)) for v in ("gone", "count")]
    L += ["top1 = max(top1, p1.health)", "top2 = max(top2, p2.health)",
          "back = p1.health >= top1 && p2.health >= top2 && p1.x > -0.85 && p1.x < 0.85 && p2.x > -0.85 && p2.x < 0.85"]
    for i, (name, x, _) in enumerate(BREAKS):
        L += ["gone%d = max(gone%d * (1 - back), max(p1.x, p2.x) > %g)" % (i, i, x + 0.15), "count%d = (count%d + 1) * (gone%d > 0)" % (i, i, i),
              "when count%d > 0 && count%d < 2" % (i, i), "  play assets/crash.wav", "end"]
        L += ["part.%d.hidden = gone%d" % (k, i) for k in parts[name]]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- Blender scene
def scene(folder, blend):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {}

    def material(name, cut=False):
        if name not in mats:
            m = mats[name] = bpy.data.materials.new(name)
            m.use_nodes = m.use_backface_culling = True
            nt = m.node_tree
            b = nt.nodes["Principled BSDF"]
            b.inputs["Roughness"].default_value = 0.85
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(folder, name + ".png"))
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            if cut:
                r = nt.nodes.new("ShaderNodeMath")
                r.operation = "ROUND"
                nt.links.new(t.outputs["Alpha"], r.inputs[0])
                nt.links.new(r.outputs[0], b.inputs["Alpha"])
        return mats[name]

    def mesh(name, faces, mat=None, cut=False):
        """faces: (four corners, uvs, direction the face looks)."""
        verts, polys, uvs = [], [], []
        for pts, uv, look in faces:
            pts = [Vector(p) for p in pts]
            if (pts[1] - pts[0]).cross(pts[2] - pts[1]).dot(Vector(look)) < 0:
                pts, uv = pts[::-1], uv[::-1]
            polys.append(list(range(len(verts), len(verts) + len(pts))))
            verts += pts
            uvs += uv
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], polys)
        layer = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
        if mat:
            me.materials.append(material(mat, cut))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o

    up = (0, 0, 1)

    def floor(x0, x1, half, z, tile):
        return [([(x0, -half, z), (x1, -half, z), (x1, half, z), (x0, half, z)],
                 [(x0 / tile, -half / tile), (x1 / tile, -half / tile), (x1 / tile, half / tile), (x0 / tile, half / tile)], up)]

    def side(x0, x1, y, z0, z1, tile, look):
        return ([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(x0 / tile, 0), (x1 / tile, 0), (x1 / tile, 1), (x0 / tile, 1)], look)

    def across(x, y0, y1, z0, z1, tile, look):
        return ([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(y0 / tile, 0), (y1 / tile, 0), (y1 / tile, 1), (y0 / tile, 1)], look)

    def box(x0, x1, y0, y1, z0, z1, tile=1.5):
        return [side(x0, x1, y0, z0, z1, tile, (0, -1, 0)), side(x0, x1, y1, z0, z1, tile, (0, 1, 0)),
                across(x0, y0, y1, z0, z1, tile, (-1, 0, 0)), across(x1, y0, y1, z0, z1, tile, (1, 0, 0)),
                ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], up)]
    first, rail = BREAKS[0][1], BREAKS[-1][1]
    wall = HALF + 0.3                                 # pictures stand a little behind the invisible stops
    mesh("tatami", floor(LEFT - 0.3, first, wall, 0, 2.0), "tatami")
    mesh("boards", floor(first, rail + 0.15, wall, 0, 2.0), "wood")
    # One object per piece and side: each fades by itself when the camera goes behind it (FADES)
    inner = BREAKS[-2][1]
    for s, name in ((-1, "a"), (1, "b")):
        mesh("side_" + name, [side(LEFT - 0.3, inner, s * wall, 0, HEIGHT, 3.0, (0, -s, 0))], "panel")
        posts = [side(inner, rail, s * wall, RAIL - 0.1, RAIL, 1.5, (0, -s, 0))]                 # veranda: side rail
        for _, x, _ in BREAKS:                        # posts stay when a wall is gone
            posts += box(x - 0.09, x + 0.09, min(s * wall, s * (wall - 0.18)), max(s * wall, s * (wall - 0.18)), 0, HEIGHT)
        mesh("posts_" + name, posts, "wood")
    mesh("back", [across(LEFT - 0.3, -wall, wall, 0, HEIGHT, 3.0, (1, 0, 0))], "panel")
    for name, x, _ in BREAKS[:-1]:
        mesh("beam_" + name, box(x - 0.09, x + 0.09, -wall, wall, HEIGHT, HEIGHT + 0.2), "wood")
    mesh("step", [across(rail + 0.15, -wall, wall, -DROP, 0, 1.5, (1, 0, 0))], "wood")
    for name, x, strength in BREAKS[:-1]:
        mesh(name, [across(x - 0.03, -wall + 0.18, wall - 0.18, 0, HEIGHT, 3.0, (-1, 0, 0)), across(x + 0.03, -wall + 0.18, wall - 0.18, 0, HEIGHT, 3.0, (1, 0, 0))],
             "shoji_hard" if strength > 100 else "shoji")
    bars = box(rail - 0.05, rail + 0.05, -wall + 0.18, wall - 0.18, RAIL - 0.1, RAIL)
    for k in range(9):
        y = (-wall + 0.4) + k * (2 * wall - 0.8) / 8
        bars += box(rail - 0.035, rail + 0.035, y - 0.035, y + 0.035, 0, RAIL - 0.1)
    mesh(BREAKS[-1][0], bars, "wood")
    mesh("garden", floor(rail + 0.1, END + 8, 14, -DROP, 9.0) + floor(LEFT - 12, rail + 0.1, 14, -DROP - 0.02, 9.0), "garden")
    fence = [side(rail + 0.15, END + 0.3, s * (GARDEN_HALF + 0.3), -DROP, -DROP + 1.4, 3.0, (0, -s, 0)) for s in (-1, 1)]
    mesh("garden_wall", fence + [across(END + 0.3, -GARDEN_HALF - 0.3, GARDEN_HALF + 0.3, -DROP, -DROP + 1.4, 3.0, (-1, 0, 0))], "wood")
    trees = []
    for x, y in ((END - 20.5 + a, b) for a, b in ((14.5, 6.6), (17.5, 7.4), (20.0, 6.4), (22.4, 2.6), (22.8, -2.8), (20.0, -6.4), (17.5, -7.4), (14.5, -6.6))):
        z0, uv = -DROP, [(0, 0), (1, 0), (1, 1), (0, 1)]
        dx, dy = (1.9, 0) if abs(y) > 5 else (0, 1.9)
        q = [(x - dx, y - dy, z0), (x + dx, y + dy, z0), (x + dx, y + dy, z0 + 4.2), (x - dx, y - dy, z0 + 4.2)]
        trees.append((q, uv, (0, -y, 0) if dx else (-1, 0, 0)))
    mesh("trees", trees, "tree", cut=True)
    ring = [(8 + 34 * math.cos(a), 34 * math.sin(a)) for a in (2 * math.pi * i / 32 for i in range(33))]
    mesh("sky", [([(*ring[i], -4), (*ring[i + 1], -4), (*ring[i + 1], 22), (*ring[i], 22)],
                  [(i / 16, 0), ((i + 1) / 16, 0), ((i + 1) / 16, 1), (i / 16, 1)], (8 - ring[i][0], -ring[i][1], 0)) for i in range(32)], "sky")
    # guides: not drawn in the game
    mesh("ring", floor(LEFT, rail, HALF, 0, 1)).display_type = "WIRE"
    for name, x in (("spawn_1", -START), ("spawn_2", START)):
        e = bpy.data.objects.new(name, None)
        e.location = (x, 0, 0)
        bpy.context.scene.collection.objects.link(e)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


# ---------------------------------------------------------------- stage
def rect(x0, x1, half, y):
    a, b, c, d = [x0, y, -half], [x1, y, -half], [x1, y, half], [x0, y, half]
    return [[a, c, b], [a, d, c]]


def rules(j):
    """Everything the engine needs to know: floor, stops, breakable walls, the drop and the damage of going through."""
    rail = BREAKS[-1][1]
    A = j["arena"]
    A.update(half_x=END, half_z=GARDEN_HALF, ground_policy="map", floor_height=-DROP,
             floor_triangles=rect(LEFT - 0.3, rail + 0.15, HALF + 0.3, 0.0) + rect(rail + 0.15, END + 0.3, GARDEN_HALF + 0.3, -DROP),
             outline=[[LEFT, -HALF], [rail, -HALF], [rail, -GARDEN_HALF], [END, -GARDEN_HALF], [END, GARDEN_HALF], [rail, GARDEN_HALF], [rail, HALF], [LEFT, HALF]],
             walls=[[x, -HALF, x, HALF] for _, x, _ in BREAKS], wall_durability=[s for _, _, s in BREAKS])
    A["edges"] = ["wall"] * len(A["outline"])
    j["hazards"] = [{"name": name, "low": [x + 0.3, -GARDEN_HALF], "high": [x + 1.4, GARDEN_HALF], "damage": BREAK_DAMAGE, "only_when_hit": True, "uses": 1}
                    for name, x, _ in BREAKS]
    j["motions"] = [{"name": "ledge", "area": [[rail + 0.15, -GARDEN_HALF], [END, -GARDEN_HALF], [END, GARDEN_HALF], [rail + 0.15, GARDEN_HALF]],
                     "knocked": "pit_knocked", "clearance": 1.1, "look_over": 0, "call_at": -DROP - 5, "call_after": 36}]


def main():
    tex, blend, stage = os.path.join(OUT, "textures_dojo"), os.path.join(OUT, "dojo.blend"), os.path.join(OUT, STAGE)
    os.makedirs(tex, exist_ok=True)
    textures(tex)
    sys.path.insert(0, os.path.join(FE, "Runtime", "engine", "editor", "python"))
    from creator import stage_blender
    from creator.stage_layout_data import validate_layout
    blender = os.environ.get("BLENDER") or stage_blender.find_blender()
    subprocess.run([str(blender), "--background", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__),
                    "--", "scene", tex, blend], check=True, stdout=subprocess.DEVNULL)
    if os.path.exists(stage):
        shutil.rmtree(stage)                          # made by this script only
    stage_blender.import_blend(blend, blender=blender, output=stage, scale=1.0, name=STAGE, import_pbr=True)
    path = os.path.join(stage, "stage.json")
    j = json.load(open(path, encoding="utf-8"))
    j["author"] = "fisharu"
    rules(j)
    parts = {name: [i for i, p in enumerate(j["model"]["parts"]) if p["name"].split(".")[0] == name] for name, _, _ in BREAKS}
    if not all(parts.values()):
        raise SystemExit("breakable walls missing from the model: %s" % [p["name"] for p in j["model"]["parts"]])
    for sub in ("plugins", "assets"):
        os.makedirs(os.path.join(stage, sub), exist_ok=True)
    crash(os.path.join(stage, "assets", "crash.wav"))
    open(os.path.join(stage, "plugins", "walls.fes"), "w", encoding="utf-8", newline="\n").write(script(parts))
    j["plugins"] = ["plugins/walls.fes"]
    j["environment"]["background"] = [0.05, 0.04, 0.09]
    j["environment"]["light"]["ambient"] = [0.62, 0.58, 0.58]
    j["environment"]["light"]["directional"] = [{"direction": [0.25, 0.93, 0.35], "color": [1.6, 1.45, 1.3]}]
    # What stands between the camera and the fighters fades out: walls, posts and beams, each piece by itself
    j["camera_occlusion"] = {"enabled": True, "margin": 0.3, "ground_height": 0.05, "fade_distance": 0.3}
    j["environment"]["shadows"] = {"enabled": True, "direction": [0.25, 0.93, 0.35], "strength": 0.55, "extent": 16, "depth": 24, "resolution": 2048}
    for p in j["model"]["parts"]:
        p.update(filter="anisotropic", cast_shadow=False, receive_shadow=p["name"].split(".")[0] in ("tatami", "boards", "garden"))
    validate_layout(j["arena"], j["player_start"])
    json.dump(j, open(path, "w", encoding="utf-8"), indent=2)
    r = subprocess.run([os.path.join(FE, "Runtime", "bin", "check_stage_bundle.exe"), path], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        raise SystemExit(1)
    print("stage:", path)


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1] == "scene":
        scene(*sys.argv[sys.argv.index("--") + 2:][:2])
    else:
        main()
