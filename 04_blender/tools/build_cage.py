"""Test stage: an eight-sided cage with walls close enough to reach. Everything is our own (textures are drawn here).

    <FightingEngine python> build_cage.py        textures -> Blender scene -> FightingEngine stage, about a minute
    Output: 07_test/stages/test_cage.blend and 07_test/stages/TestCage/stage.json (open that in the editor's Stage window)

The scene can also be edited by hand in Blender and imported with View > Stage Settings > Blender or GLB.
Fence panels face inwards only, so the ones between the camera and the fighters are not drawn.
"""
import json
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "07_test", "stages")
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0")

WALL = 4.0            # metres from the centre to where fighters are stopped (Tekken-like closeness, for wall tests)
FENCE = 4.3           # the visible fence stands a little behind that, so a body leaning on it doesn't go through
HEIGHT = 2.0
START = 0.75          # each fighter's distance from the centre
MAT_HALF = 4.8        # the mat image covers this many metres each way
STAGE = "TestCage"


# ---------------------------------------------------------------- textures (PIL)
def octagon(r, n=8):
    """Corners of an octagon (or n sides) whose flat sides are r from the centre."""
    c, step = r / math.cos(math.pi / n), 2 * math.pi / n
    return [(c * math.cos(step * (i + 0.5)), c * math.sin(step * (i + 0.5))) for i in range(n)]


def textures(folder):
    import random
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    size, over = 2048, 2
    n = size * over
    px = n / (2 * MAT_HALF)
    at = lambda p: (n / 2 + p[0] * px, n / 2 - p[1] * px)
    im = Image.new("RGB", (n, n), (30, 32, 38))
    d = ImageDraw.Draw(im)
    d.polygon([at(p) for p in octagon(WALL + 0.02)], fill=(112, 115, 120))
    for r in (1, 2, 3):                               # one ring per metre
        d.line([at(p) for p in octagon(r)] + [at(octagon(r)[0])], fill=(70, 73, 80), width=int(0.03 * px))
    red, dark = (170, 38, 34), (34, 36, 42)
    # emblem: an eight-point star inside an octagon band
    d.polygon([at(p) for p in octagon(1.55)], fill=dark)
    d.polygon([at(p) for p in octagon(1.42)], fill=(150, 151, 152))
    for k in range(8):
        a = k * math.pi / 4
        tip, side = 1.30 if k % 2 == 0 else 0.95, 0.34
        p = (tip * math.cos(a), tip * math.sin(a))
        l, r_ = [(side * math.cos(a + s), side * math.sin(a + s)) for s in (math.pi / 8, -math.pi / 8)]
        d.polygon([at((0, 0)), at(l), at(p)], fill=red)
        d.polygon([at((0, 0)), at(r_), at(p)], fill=dark)
    try:
        font = ImageFont.truetype("arialbd.ttf", int(0.36 * px))
    except OSError:
        font = ImageFont.load_default()
    for y, text in ((-2.45, "TEST CAGE"), (2.45, "TEST CAGE")):
        d.text(at((0, y)), text, font=font, fill=dark, anchor="mm")
    small = font.font_variant(size=int(0.16 * px)) if hasattr(font, "font_variant") else font
    for r in (1, 2, 3):
        for s in (-1, 1):
            if r > 1:
                d.text(at((s * r - s * 0.14, 0.16)), "%d m" % r, font=small, fill=(38, 40, 46), anchor="mm")
    im = im.resize((size, size), Image.LANCZOS)
    random.seed(8)                                    # light canvas grain, so movement over the mat can be seen
    grain = Image.effect_noise((size, size), 14).filter(ImageFilter.GaussianBlur(0.8))
    im = Image.blend(im, Image.merge("RGB", (grain,) * 3), 0.10)
    im.save(os.path.join(folder, "mat.png"))

    m = 512                                           # chain link, repeats
    w = Image.new("L", (m * 2, m * 2), 0)
    d = ImageDraw.Draw(w)
    step = m * 2 // 4
    for i in range(-4, 9):
        d.line([(i * step, 0), (i * step + m * 2, m * 2)], fill=255, width=26)
        d.line([(i * step, 0), (i * step - m * 2, m * 2)], fill=255, width=26)
    w = w.resize((m, m), Image.LANCZOS)
    Image.merge("RGBA", [Image.new("L", (m, m), v) for v in (26, 28, 32)] + [w]).save(os.path.join(folder, "fence.png"))

    pad = Image.new("RGB", (256, 256), (30, 32, 38))
    ImageDraw.Draw(pad).rectangle((0, 96, 256, 160), fill=red)
    pad.save(os.path.join(folder, "pad.png"))
    back = Image.new("RGB", (8, 256))                 # dark hall with a soft glow at the bottom
    for y in range(256):
        g = (y / 255) ** 2.2
        ImageDraw.Draw(back).line([(0, y), (8, y)], fill=(int(12 + 40 * g), int(14 + 46 * g), int(20 + 62 * g)))
    back.save(os.path.join(folder, "hall.png"))
    Image.new("RGB", (8, 8), (24, 26, 31)).save(os.path.join(folder, "ground.png"))


# ---------------------------------------------------------------- scene (runs inside Blender)
def scene(folder, blend):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)

    def material(name, image, rough=0.9, cut=False):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(folder, image))
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if cut:                                       # exported as glTF alpha mask
            r = nt.nodes.new("ShaderNodeMath")
            r.operation = "ROUND"
            nt.links.new(t.outputs["Alpha"], r.inputs[0])
            nt.links.new(r.outputs[0], b.inputs["Alpha"])
        return mat

    def mesh(name, faces, mat=None, inward=None):
        """faces: list of (corners, uvs). inward: turn every face towards that point."""
        verts, polys, uvs = [], [], []
        for pts, uv in faces:
            pts = [Vector(p) for p in pts]
            normal = (pts[1] - pts[0]).cross(pts[2] - pts[1])
            if inward is not None and normal.dot(Vector(inward) - sum(pts, Vector()) / len(pts)) < 0:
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
            me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o

    centre, up = (0, 0, 1.0), (0, 0, 50)
    flat = lambda pts, z: [(x, y, z) for x, y in pts]
    ring_uv = lambda pts: [(0.5 + x / (2 * MAT_HALF), 0.5 + y / (2 * MAT_HALF)) for x, y in pts]
    deck = octagon(FENCE + 0.02)
    mesh("mat", [(flat(deck, 0), ring_uv(deck))], material("mat", "mat.png"), up)
    fence, pads, posts = [], [], []
    inner, outer = octagon(FENCE), octagon(FENCE + 0.02)
    for i in range(8):
        a, b = inner[i], inner[(i + 1) % 8]
        long = math.dist(a, b)
        quad = lambda z0, z1, k=1.0: [(a[0] * k, a[1] * k, z0), (b[0] * k, b[1] * k, z0), (b[0] * k, b[1] * k, z1), (a[0] * k, a[1] * k, z1)]
        fence.append((quad(0, HEIGHT), [(0, 0), (long * 2, 0), (long * 2, HEIGHT * 2), (0, HEIGHT * 2)]))
        stripe = [(0, 0), (1, 0), (1, 1), (0, 1)]
        pads.append((quad(0, 0.22, 0.995), stripe))
        pads.append((quad(HEIGHT - 0.12, HEIGHT + 0.06, 0.995), stripe))
        # post: two faces with an edge towards the centre
        c, prev = Vector((*a, 0)), Vector((*inner[i - 1], 0))
        s1, s2 = c + (Vector((*b, 0)) - c).normalized() * 0.13, c + (prev - c).normalized() * 0.13
        tip = c * 0.975
        for p, q in ((s1, tip), (tip, s2)):
            posts.append(([(p.x, p.y, 0), (q.x, q.y, 0), (q.x, q.y, HEIGHT + 0.12), (p.x, p.y, HEIGHT + 0.12)], [(0, 0.05), (1, 0.05), (1, 0.3), (0, 0.3)]))
    mesh("fence", fence, material("fence", "fence.png", 0.6, cut=True), centre)
    pad = material("pad", "pad.png", 0.7)
    mesh("pads", pads, pad, centre)
    mesh("posts", posts, pad, centre)
    # raised platform edge, hall floor and walls
    skirt = [([(*outer[i], 0), (*outer[(i + 1) % 8], 0), (*outer[(i + 1) % 8], -0.9), (*outer[i], -0.9)], [(0, 0), (1, 0), (1, 1), (0, 1)]) for i in range(8)]
    ground = material("ground", "ground.png")
    for o in [mesh("platform", skirt, ground, centre)]:
        o.data.flip_normals()                         # seen from outside
    hall = octagon(22, 48)
    mesh("hall_floor", [(flat(hall, -0.9), [(0, 0)] * 48)], ground, up)
    mesh("hall", [([(*hall[i], -0.9), (*hall[(i + 1) % 48], -0.9), (*hall[(i + 1) % 48], 14), (*hall[i], 14)], [(0, 0), (1, 0), (1, 1), (0, 1)])
                  for i in range(48)], material("hall", "hall.png", 1.0), centre)
    # guides: not drawn in the game
    area = octagon(WALL)
    mesh("ring", [(flat(area, 0), ring_uv(area))], None, up).display_type = "WIRE"
    for name, x in (("spawn_1", -START), ("spawn_2", START)):
        e = bpy.data.objects.new(name, None)
        e.location = (x, 0, 0)
        bpy.context.scene.collection.objects.link(e)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    tex, blend, stage = os.path.join(OUT, "textures"), os.path.join(OUT, "test_cage.blend"), os.path.join(OUT, STAGE)
    os.makedirs(tex, exist_ok=True)
    textures(tex)
    sys.path.insert(0, os.path.join(FE, "Runtime", "engine", "editor", "python"))
    from creator import stage_blender
    blender = os.environ.get("BLENDER") or stage_blender.find_blender()
    subprocess.run([str(blender), "--background", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__),
                    "--", "scene", tex, blend], check=True, stdout=subprocess.DEVNULL)
    if os.path.exists(stage):
        shutil.rmtree(stage)                          # made by this script only
    stage_blender.import_blend(blend, blender=blender, output=stage, scale=1.0, name="Test Cage", import_pbr=True)
    # the importer keeps only the ring's square bounds: give it the eight sides, as walls
    path = os.path.join(stage, "stage.json")
    j = json.load(open(path, encoding="utf-8"))
    j["author"] = "fisharu"
    j["arena"]["outline"] = [[round(x, 4), round(y, 4)] for x, y in octagon(WALL)]
    j["arena"]["edges"] = ["wall"] * 8
    j["arena"]["half_x"] = j["arena"]["half_z"] = WALL
    j["environment"]["background"] = [0.01, 0.012, 0.018]
    j["environment"]["light"]["ambient"] = [0.62, 0.63, 0.66]
    j["environment"]["light"]["directional"] = [{"direction": [0.25, 0.93, 0.35], "color": [1.7, 1.68, 1.62]}]
    j["environment"]["shadows"] = {"enabled": True, "direction": [0.25, 0.93, 0.35], "strength": 0.6, "extent": 10, "depth": 16, "resolution": 2048}
    for part in j["model"]["parts"]:
        part.update(filter="anisotropic", cast_shadow=False, receive_shadow=part["name"] == "mat")
    from creator.stage_layout_data import validate_layout
    validate_layout(j["arena"], j["player_start"])
    json.dump(j, open(path, "w", encoding="utf-8"), indent=2)
    r = subprocess.run([os.path.join(FE, "Runtime", "bin", "check_stage_bundle.exe"), os.path.join(stage, "stage.json")], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        raise SystemExit(1)
    print("stage:", os.path.join(stage, "stage.json"))


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1] == "scene":
        scene(*sys.argv[sys.argv.index("--") + 2:][:2])
    else:
        main()
