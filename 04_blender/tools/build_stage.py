"""Builds a stage out of a design (stage_designs.py) and the files you put in its folder.

    <FightingEngine python> build_stage.py NeonAlley            stage in 07_test/stages/NeonAlley/stage.json
    <FightingEngine python> build_stage.py NeonAlley --check    only looks at the files: size, triangles, what is missing
    <FightingEngine python> build_stage.py NeonAlley --pictures also three pictures of it (07_test/stages/pictures): fight, above, and one by the engine

Your files: 07_test/stages/assets/<stage>/<name>.glb (models) and <name>.png or .jpg (pictures). Names: see the design.
What is missing is replaced by simple bodies, so a stage can be played from the first day.
Every model is put on the floor, centred, brought to its size, thinned out if it has far too many triangles; pictures above 2048 are made smaller.
The scale and the origin in your file don't matter; only its proportions and its front do.
"""
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stage_designs import STAGES  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "07_test", "stages")
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0")
ROOM = 4.5                                         # least depth of a fighting area, see layout()
SKY = 130                         # metres from the middle to the sky picture
BREAK_DAMAGE = 4                                   # as in build_dojo.py
LARGEST = 2048                                     # pictures on models
# the editor's light moods (View > Stage Settings > Lights), the bright ones toned down after photos with render_stage.exe: ambient, main light, its side and height, second light
MOODS = {"Clear Day": ([0.3, 0.35, 0.44], [1.5, 1.4, 1.25], -35, 53, [0.2, 0.24, 0.3]), "Sunset": ([0.24, 0.17, 0.24], [1.9, 0.9, 0.42], 68, 16, [0.16, 0.2, 0.36]),
         "Moonlight": ([0.16, 0.22, 0.38], [0.50, 0.85, 1.6], -54, 38, [0.14, 0.19, 0.38]), "Neon": ([0.2, 0.14, 0.32], [0.18, 1.0, 1.7], -61, 32, [1.4, 0.1, 0.6])}
# weather: picture, colour, height of the source, direction, speed in metres per FRAME, size, life in frames, new ones per frame and source.
# A source is one point, and each particle starts at a random angle: so one particle is a cluster of drops or flakes, and the sources stand scattered.
DROPS = {"rain": ("drops", [0.75, 0.86, 1, 0.55], 6.5, [0.04, -1, 0], [0.17, 0.23], [1.2, 1.8], 38, 0.35), "snow": ("flakes", [1, 1, 1, 0.95], 6, [0.25, -1, 0.1], [0.012, 0.02], [1.2, 2.0], 460, 0.02),
         "petals": ("petals", [1, 0.85, 0.95, 0.95], 5, [1, -0.45, 0.2], [0.012, 0.024], [1.3, 2.2], 480, 0.007), "dust": ("flakes", [1, 0.8, 0.55, 0.4], 0.6, [-1, 0.03, 0], [0.14, 0.2], [0.8, 1.4], 90, 0.03)}


def folder(name):
    return os.path.join(OUT, "assets", name)


def find(name, asset, ends):
    for e in ends:
        p = os.path.join(folder(name), asset + e)
        if os.path.exists(p):
            return p


# ---------------------------------------------------------------- stand-in pictures
def stand_ins(name, d, tex):
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(5)
    tone = {"wet_asphalt": (38, 38, 48), "deck_planks": (120, 84, 54), "prairie": (176, 132, 66), "flower_carpet": (52, 84, 78), "court_stone": (142, 144, 150), "snow_garden": (222, 230, 238),
            "roof_concrete": (158, 150, 144), "gym_roof": (70, 104, 88)}
    skies = {"neon_sky": ((14, 10, 34), (92, 36, 104)), "sunset_sky": ((92, 48, 104), (255, 150, 70)), "moon_sky": ((8, 14, 40), (52, 78, 134)), "mountain_sky": ((104, 146, 200), (226, 234, 242)), "dusk_sky": ((58, 44, 98), (244, 146, 104))}
    out = {}
    for im in d["images"]:
        n, p = im["name"], find(name, im["name"], (".png", ".jpg", ".jpeg", ".webp"))
        out[n] = os.path.join(tex, n + ".png")
        if p:
            i = Image.open(p)
            i = i.convert("RGBA" if im["clear"] else "RGB")
            if max(i.size) > 4096:
                i.thumbnail((4096, 4096))
            i.save(out[n])
        elif n in skies:
            a, b = skies[n]
            i = Image.new("RGB", (2048, 1024))
            q = ImageDraw.Draw(i)
            for y in range(1024):
                k = min(1, y / 768) ** 1.5
                q.line([(0, y), (2048, y)], fill=tuple(int(u + (v - u) * k) for u, v in zip(a, b)))
            if n in ("neon_sky", "dusk_sky"):
                x = 0
                while x < 2048:
                    w, h = rnd.randint(30, 90), rnd.randint(30, 190)
                    q.rectangle([x, 780 - h, x + w, 1024], fill=tuple(int(v * .45) for v in b))
                    for _ in range(h // 9):
                        u, v = x + rnd.randint(3, w - 4), rnd.randint(784 - h, 770)
                        q.rectangle([u, v, u + 2, v + 3], fill=(255, 214, 140) if n == "dusk_sky" or rnd.random() < .5 else (90, 230, 255))
                    x += w
            if n in ("moon_sky", "dusk_sky"):
                for _ in range(500 if n == "moon_sky" else 60):
                    u, v = rnd.randint(0, 2047), rnd.randint(0, 520)
                    q.point((u, v), fill=(230, 236, 255))
            i.save(out[n])
        elif n == "moon":
            i = Image.new("RGBA", (1024, 1024), (240, 236, 214, 0))
            q = ImageDraw.Draw(i)
            q.ellipse([4, 4, 1019, 1019], fill=(244, 240, 222, 255))
            for _ in range(60):
                a, r, s = rnd.uniform(0, 6.3), 440 * math.sqrt(rnd.random()), rnd.randint(8, 60)
                x, y = 512 + r * math.cos(a), 512 + r * math.sin(a)
                q.ellipse([x - s, y - s, x + s, y + s], fill=(222 + rnd.randint(-10, 8),) * 2 + (206, 255))
            i.save(out[n])
        elif n == "fence":
            i = Image.new("RGBA", (1024, 1024), (170, 178, 186, 0))
            q = ImageDraw.Draw(i)
            for k in range(-16, 17):
                q.line([(k * 64, 0), (k * 64 + 1024, 1024)], fill=(170, 178, 186, 255), width=7)
                q.line([(k * 64 + 1024, 0), (k * 64, 1024)], fill=(150, 158, 166, 255), width=7)
            for y in (0, 1000):
                q.rectangle([0, y, 1024, y + 24], fill=(120, 128, 136, 255))
            q.rectangle([0, 0, 20, 1024], fill=(120, 128, 136, 255))
            i.save(out[n])
        else:
            c = tone[n]
            i = Image.new("RGB", (1024, 1024), c)
            q = ImageDraw.Draw(i)
            if n in ("deck_planks", "gym_roof"):
                for y in range(0, 1024, 128):
                    k = rnd.randint(-10, 10)
                    q.rectangle([0, y, 1024, y + 122], fill=tuple(v + k for v in c))
                    q.line([(0, y + 125), (1024, y + 125)], fill=tuple(v // 2 for v in c), width=5)
            elif n in ("court_stone", "roof_concrete"):
                s = 256 if n == "court_stone" else 512
                for x in range(0, 1024, s):
                    for y in range(0, 1024, s):
                        k = rnd.randint(-9, 9)
                        q.rectangle([x + 4, y + 4, x + s - 4, y + s - 4], fill=tuple(v + k for v in c))
            elif n == "flower_carpet":
                for _ in range(2600):
                    x, y, s = rnd.randint(0, 1023), rnd.randint(0, 1023), rnd.randint(3, 8)
                    q.ellipse([x, y, x + s, y + s], fill=rnd.choice(((236, 240, 255), (206, 214, 250), (226, 170, 214), (34, 62, 58))))
            elif n == "wet_asphalt":
                for _ in range(9):
                    x, y, s = rnd.randint(0, 900), rnd.randint(0, 900), rnd.randint(50, 130)
                    q.ellipse([x, y, x + 2 * s, y + s], fill=(26, 28, 44))
            elif n == "prairie":
                for _ in range(1800):
                    x, y = rnd.randint(-60, 1023), rnd.randint(0, 1023)
                    q.line([(x, y), (x + rnd.randint(20, 90), y)], fill=tuple(v + rnd.randint(-34, 26) for v in c), width=3)
            noise = Image.effect_noise(i.size, 40).convert("L")
            Image.blend(i, Image.merge("RGB", (noise,) * 3), .07).save(out[n])
    for n, count, w, h, colour in (("drops", 14, 2, 4, (255, 255, 255)), ("flakes", 9, 5, 5, (255, 255, 255)), ("petals", 5, 9, 5, (255, 214, 236))):
        i = Image.new("RGBA", (512, 512), colour + (0,))
        q = ImageDraw.Draw(i)
        for _ in range(count):
            a, r, k = rnd.uniform(0, 6.3), 235 * math.sqrt(rnd.random()), rnd.uniform(0.6, 1.3)
            x, y = 256 + r * math.cos(a), 256 + r * math.sin(a)
            q.ellipse([x - w * k, y - h * k, x + w * k, y + h * k], fill=colour + (255,))
        i.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(tex, n + ".png"))
    return out


# ---------------------------------------------------------------- Blender
def scene(name, tex, blend, pictures):
    import bpy
    from mathutils import Matrix, Vector
    d = STAGES[name]
    A = d["arena"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    link = bpy.context.scene.collection.objects.link
    mats, report = {}, []

    def material(key, colour=None, picture=None, clear=False, glow=0.0, rough=0.85, own_light=False):
        if key in mats:
            return mats[key]
        m = mats[key] = bpy.data.materials.new(key)
        m.use_nodes = True
        m.use_backface_culling = not clear
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        if picture:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(picture, check_existing=True)
            if own_light:                             # skies: the lamps must not reach them, or the ring of faces shows stripes
                b.inputs["Base Color"].default_value = (0, 0, 0, 1)
                b.inputs["Specular IOR Level"].default_value = 0
            else:
                nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            if clear:
                r = nt.nodes.new("ShaderNodeMath")
                r.operation = "ROUND"
                nt.links.new(t.outputs["Alpha"], r.inputs[0])
                nt.links.new(r.outputs[0], b.inputs["Alpha"])
            if glow:
                nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        else:
            h = colour.lstrip("#")
            c = [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [1]
            b.inputs["Base Color"].default_value = c
            b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = glow
        return m

    def mesh(key, faces, m):
        """faces: (corners, uvs, direction the face looks)"""
        v, p, uv = [], [], []
        for pts, t, look in faces:
            pts = [Vector(q) for q in pts]
            if (pts[1] - pts[0]).cross(pts[2] - pts[1]).dot(Vector(look)) < 0:
                pts, t = pts[::-1], t[::-1]
            p.append(list(range(len(v), len(v) + len(pts))))
            v += pts
            uv += t
        me = bpy.data.meshes.new(key)
        me.from_pydata(v, [], p)
        layer = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
        if m:
            me.materials.append(m)
        o = bpy.data.objects.new(key, me)
        link(o)
        return o

    def floor(x0, x1, y0, y1, z, tile):
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return ([(x, y, z) for x, y in q], [(x / tile, y / tile) for x, y in q], (0, 0, 1))

    def sketch(a):
        """The stand-in: one mesh out of simple bodies"""
        import bmesh
        bm, slots = bmesh.new(), []
        for s in a["sketch"]:
            kind, x, y, z = s[:4]
            before = set(bm.faces)
            if kind == "b":
                w, dd, h, c = s[4:]
                bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((w, dd, h, 1)))
            elif kind == "c":
                r, h, c = s[4:7]
                bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=s[7] if len(s) > 7 else r, depth=h, matrix=Matrix.Translation((x, y, z + h / 2)))
            else:
                r, c = s[4:]
                bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation((x, y, z)))
            if c not in slots:
                slots.append(c)
            for f in set(bm.faces) - before:
                f.material_index = slots.index(c)
        me = bpy.data.meshes.new(a["name"])
        bm.to_mesh(me)
        bm.free()
        me.uv_layers.new(name="UVMap")
        for c in slots:
            bright = max(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 200
            me.materials.append(material("%s_%s_%g" % (name, c, a["glow"] if bright else 0), colour=c, glow=a["glow"] if bright else 0))
        return me

    def model(a, path):
        """The finished file: one mesh, on the floor, in the middle, at its size"""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        helper = {b.custom_shape for o in new if o.type == "ARMATURE" for b in o.pose.bones}      # Blender's own balls for bones
        parts = [o for o in new if o.type == "MESH" and o not in helper]
        bpy.context.view_layer.update()
        for o in parts:
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.parent, o.matrix_world = None, Matrix()
            o.modifiers.clear()
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        for x in new:
            try:
                if x is not o:
                    bpy.data.objects.remove(x)
            except ReferenceError:                    # already joined into the first
                pass
        co = [v.co for v in o.data.vertices]
        lo, hi = (Vector([f(c[i] for c in co) for i in range(3)]) for f in (min, max))
        size = hi - lo
        k = [w / max(s, 1e-6) for w, s in zip(a["size"], size)]
        s = sorted(k)[1]                              # the middle one of the three: keeps the proportions
        o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
        o.data.calc_loop_triangles()
        n = len(o.data.loop_triangles)
        note = "%s.glb: %d triangles (planned %d), %.2f x %.2f x %.2f m (planned %.2f x %.2f x %.2f)" % (a["name"], n, a["triangles"], *(size * s), *a["size"])
        if max(k) / min(k) > 1.6:
            note += "  PROPORTIONS differ: maybe turned the wrong way?"
        if n > 1.5 * a["triangles"]:
            mod = o.modifiers.new("less", "DECIMATE")
            mod.ratio = a["triangles"] / n
            bpy.ops.object.modifier_apply(modifier="less")
            note += "  -> thinned out"
        for m in o.data.materials:
            for t in [q for q in (m.node_tree.nodes if m and m.use_nodes else []) if q.type == "TEX_IMAGE" and q.image]:
                if max(t.image.size) > LARGEST:
                    f = LARGEST / max(t.image.size)
                    t.image.scale(int(t.image.size[0] * f), int(t.image.size[1] * f))
                if a.get("tint") and t.image.colorspace_settings.name == "sRGB":      # colour pictures only, no normal or roughness maps
                    import numpy as np
                    px = np.empty(len(t.image.pixels), "f4")   # colours for daylight in a night stage
                    t.image.pixels.foreach_get(px)
                    px.reshape(-1, 4)[:, :3] *= a["tint"]
                    t.image.pixels.foreach_set(px)
                    t.image.pack()
            if a["glow"] and m and m.use_nodes:
                b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
                if b and b.inputs["Base Color"].links:
                    m.node_tree.links.new(b.inputs["Base Color"].links[0].from_socket, b.inputs["Emission Color"])
                    b.inputs["Emission Strength"].default_value = a["glow"]
        report.append(note)
        me = o.data
        bpy.data.objects.remove(o)
        return me
    pic = lambda n: os.path.join(tex, n + ".png")
    L, R, H = A["left"], A["right"], A["half"]
    end, half2, drop = A["second"] if "second" in A else (R, H, 0)
    edge = d.get("floor_edge", 6)
    mesh("floor", [floor(L - edge if edge > 1 else L - 14, R + 0.1 if "second" in A else R + edge, -H - edge, H + edge, 0, 4)], material(d["floor"], picture=pic(d["floor"]), rough=0.35 if "wet" in d["floor"] else 0.9))
    if "second" in A:
        mesh("floor_2", [floor(R + 0.1, end + (edge if edge > 1 else 14), -half2 - edge, half2 + edge, -drop, 4)], material(d["second_floor"] + "_2", picture=pic(d["second_floor"]), rough=0.35 if "wet" in d["floor"] else 0.9))
        if drop and edge > 1:
            mesh("step", [([(R + 0.1, y0, -drop), (R + 0.1, y1, -drop), (R + 0.1, y1, 0), (R + 0.1, y0, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 0, 0)) for y0, y1 in ((-half2 - edge, half2 + edge),)], material("step", colour="#6b6a6e"))
    if "ground" in d:
        g, z, _ = d["ground"]
        mesh("ground", [floor(-170, 170, -170, 170, z, 14)], material(g, picture=pic(g)))
    ring = [(SKY * math.cos(a), SKY * math.sin(a)) for a in (2 * math.pi * i / 48 for i in range(49))]
    mesh("sky", [([(*ring[i], -45), (*ring[i + 1], -45), (*ring[i + 1], 135), (*ring[i], 135)], [(-i / 48, 0), (-(i + 1) / 48, 0), (-(i + 1) / 48, 1), (-i / 48, 1)], (-ring[i][0], -ring[i][1], 0)) for i in range(48)],
         material(d["sky"], picture=pic(d["sky"]), glow=1.0, rough=1.0, own_light=True))
    if "moon" in d:
        (x, y, z), r = d["moon"]["at"], d["moon"]["radius"]
        mesh("moon", [([(x - r, y, z - r), (x + r, y, z - r), (x + r, y, z + r), (x - r, y, z + r)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, -1, 0))], material("moon", picture=pic("moon"), clear=True, glow=1.7, rough=1.0, own_light=True))

    def fence(key, p, q, h=2.6, z=0):
        w = math.dist(p, q) / 2.6
        n = (p[1] - q[1], q[0] - p[0], 0)
        f = [(*p, z), (*q, z), (*q, z + h), (*p, z + h)]
        mesh(key, [(f, [(0, 0), (w, 0), (w, 1), (0, 1)], n)], material("fence", picture=pic("fence"), clear=True))
    if A.get("fence") == "fence":
        fence("break_1", (R + 0.05, -H - 0.3), (R + 0.05, H + 0.3))
    if d.get("around") == "fence":
        fence("fence_back", (L - 0.3, H + 0.35), (R, H + 0.35))
        fence("fence_front", (L - 0.3, -H - 0.35), (R, -H - 0.35))
        fence("fence_left", (L - 0.35, -H - 0.3), (L - 0.35, H + 0.3))
    todo = []
    for a in d["assets"]:
        path = find(name, a["name"], (".glb",))
        me = model(a, path) if path else sketch(a)
        if not path:
            todo.append(a["name"])
        for i, (x, y, z, turn, s) in enumerate(a["places"]):
            o = bpy.data.objects.new("break_1" if a["name"] == A.get("fence") else "%s_%d" % (a["name"], i), me)
            o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s, 4)
            link(o)
        if len(a["places"]) > 20:                     # many small ones: a few big parts instead of a hundred
            bpy.ops.object.select_all(action="DESELECT")
            many = [o for o in bpy.data.objects if o.data is me]
            for o in many:
                o.data = me.copy()
                o.select_set(True)
            bpy.context.view_layer.objects.active = many[0]
            bpy.ops.object.join()
            bpy.context.view_layer.objects.active.name = a["name"]
    print("REPORT " + json.dumps(dict(files=report, missing=todo)))
    if pictures:
        shots(name, d, pictures)
    mesh("ring", [floor(L, R, -H, H, 0, 1)], None).display_type = "WIRE"
    for n, x in (("spawn_1", -0.75), ("spawn_2", 0.75)):
        e = bpy.data.objects.new(n, None)
        e.location = (x, 0, 0)
        link(e)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


def shots(name, d, out):
    """Two pictures: as in a fight, and from above. The two grey figures (1.8 m) are only for these."""
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene
    link, extra = sc.collection.objects.link, []

    def add(o):
        link(o)
        extra.append(o)
        return o
    for x, c in ((-0.75, (.75, .2, .15, 1)), (0.75, (.15, .35, .8, 1))):
        m = bpy.data.materials.new("figure")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
        for z, r, h in ((0.45, .17, .9), (1.2, .24, .65), (1.67, .13, .26)):
            bpy.ops.mesh.primitive_uv_sphere_add(location=(x, 0, z), radius=1)
            o = bpy.context.object
            o.scale = (r, r, h / 2)
            o.data.materials.append(m)
            extra.append(o)
    amb, main, az, el, second = MOODS[d["light"]]
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*amb, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.1
    for c, a, e in ((main, az, el), (second, az + 180, 40)):
        s = bpy.data.lights.new("sun", "SUN")
        s.energy, s.color = max(c) * 1.4, [v / max(c) for v in c]
        o = add(bpy.data.objects.new("sun", s))
        v = Vector((math.sin(math.radians(a)) * math.cos(math.radians(e)), -math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))))
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    for p, c, reach in d["points"]:
        s = bpy.data.lights.new("point", "POINT")
        s.energy, s.color, s.shadow_soft_size = 60 * max(c), [v / max(c) for v in c], .3
        add(bpy.data.objects.new("point", s)).location = p
    cam = add(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    sc.camera = cam
    cam.data.clip_end = 500
    kinds = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in kinds else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    front = [o for o in sc.objects if o.type == "MESH" and o not in extra and min((o.matrix_world @ Vector(c)).y for c in o.bound_box) < -2.5 and max((o.matrix_world @ Vector(c)).y for c in o.bound_box) < -1.0 and o.name != "sky"]
    for shot, at, to, lens in (("fight", (0, -7.0, 1.75), (0, 0, 1.45), 32), ("above", (-6, -17, 14), (2.5, 1.5, 0), 28)):
        for o in front:                               # as in the game: what stands between the camera and the fighters fades
            o.hide_render = True
        cam.data.lens, cam.location = lens, at
        cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, "%s_%s.jpg" % (name, shot))
        bpy.ops.render.render(write_still=True)
    for o in front:
        o.hide_render = False
    for o in extra:
        bpy.data.objects.remove(o)


# ---------------------------------------------------------------- stage
def layout(d):
    """What gets in the way of a fight: too little room to sidestep, or things standing inside the fighting area. Returns lines of text.
    Smallest measured in KOF: Maximum Impact: 4.5 m from the middle to the wall, most of its stages 12 m."""
    A, out = d["arena"], []
    areas = [("the arena", A["left"], A["right"], A["half"], 0)]
    if "second" in A:
        end, half2, drop = A["second"]
        areas.append(("the second area", A["right"] + (1.1 if drop else 0.1), end, half2, -drop))      # a fall ends 1.1 m behind the ledge
    out += ["%s is only %.1f m deep from the middle to the wall (at least %.1f)" % (n, h, ROOM) for n, _, _, h, _ in areas if h < ROOM]
    if d["fog"][2] <= SKY:
        out.append("the fog is complete at %g m, the sky picture stands at %d m: nobody sees it" % (d["fog"][2], SKY))
    for a in d["assets"]:
        for x, y, z, turn, size in a["places"]:
            c, s = abs(math.cos(math.radians(turn))), abs(math.sin(math.radians(turn)))
            w, t = (a["size"][0] * c + a["size"][1] * s) * size / 2, (a["size"][0] * s + a["size"][1] * c) * size / 2
            if a["name"] == A.get("fence") or a["size"][2] * size < 1:       # the breaking wall; low things like flowers
                continue
            for n, x0, x1, h, floor in areas:
                deep = min(x + w - x0, x1 - x + w, y + t + h, h - y + t)
                if deep > 0.15 and z < floor + 2.2 and z + a["size"][2] * size > floor + 0.2:
                    out.append("%s at (%.1f, %.1f) stands %.1f m inside %s" % (a["name"], x, y, deep, n))
    return out


def rect(x0, x1, half, y):
    a, b, c, e = [x0, y, -half], [x1, y, -half], [x1, y, half], [x0, y, half]
    return [[a, c, b], [a, e, c]]


def toward(azimuth, elevation):
    a, e = math.radians(azimuth), math.radians(elevation)
    return [round(math.sin(a) * math.cos(e), 4), round(math.sin(e), 4), round(math.cos(a) * math.cos(e), 4)]


def rules(name, j, tex, stage):
    d = STAGES[name]
    A, S = d["arena"], j["arena"]
    L, R, H = A["left"], A["right"], A["half"]
    outline, tri, x1, h = [[L, -H], [R, -H], [R, H], [L, H]], rect(L - 0.3, R + 0.1, H + 0.3, 0.0), R, H
    if "second" in A:
        end, half2, drop = A["second"]
        x1, h = end, max(H, half2)
        tri += rect(R + 0.1, end + 0.3, half2 + 0.3, -drop)
        outline = [[L, -H], [R, -H], [R, -half2], [end, -half2], [end, half2], [R, half2], [R, H], [L, H]]
        outline = [c for i, c in enumerate(outline) if c != outline[i - 1]]
        S.update(walls=[[R, -H, R, H]], wall_durability=[100])
        j["hazards"] = [dict(name="break_1", low=[R + 0.3, -half2], high=[R + 1.4, half2], damage=BREAK_DAMAGE, only_when_hit=True, uses=1)]
        if drop >= 0.3:
            j["motions"] = [dict(name="ledge", area=[[R + 0.15, -half2], [end, -half2], [end, half2], [R + 0.15, half2]], knocked="pit_knocked", clearance=1.1, look_over=0, call_at=-drop - 5, call_after=36)]
            if d.get("ring_out"):                      # falling loses the round; without it the fight goes on below
                j["motions"][0].update(fall="pit_fall", ring_out="pit_out", win="pit_win", call_at=-1.4)
        S["floor_height"] = -drop
    S.update(half_x=max(-L, x1), half_z=h, ground_policy="map", floor_triangles=tri, outline=outline, edges=["wall"] * len(outline))
    E, (amb, main, az, el, second) = j["environment"], MOODS[d["light"]]
    E["background"] = list(d["background"])
    E["light"] = dict(ambient=amb, directional=[dict(direction=toward(az, el), color=main), dict(direction=toward(az + 180, 40), color=second)],
                      point=[dict(position=[x, z, -y], color=list(c), range=r) for (x, y, z), c, r in d["points"]])
    own = [0.65 + 0.6 * v / max(main) for v in main]    # fighters get a brighter, less coloured light than the stage, so that they stay readable
    E["fighter_light"] = dict(ambient=[0.32 + 0.4 * v for v in amb], directional=[dict(direction=toward(az, max(el, 35)), color=own), dict(direction=toward(az + 180, 40), color=[0.6 * v for v in second])])
    c, a, b = d["fog"]
    E["fog"] = dict(color=list(c), start=a, end=b)
    E["shadows"] = dict(enabled=True, direction=toward(az, max(el, 35)), strength=0.55, extent=14, depth=22, resolution=2048)
    if d["light"] == "Neon":
        E["display"]["bloom"] = dict(enabled=True, threshold=1.0, intensity=0.35)
    P = j["model"]["parts"]
    for p in P:
        n = p["name"].split(".")[0]
        p.update(filter="anisotropic", receive_shadow=n.startswith("floor"), cast_shadow=False)
        if n == "ground":
            p["uv_scroll"] = list(  # tiles per SECOND (particles: metres per frame)
                d["ground"][2])[::-1]
    if d["particles"]:
        t, colour, height, way, speed, size, life, rate = DROPS[d["particles"]]
        os.makedirs(os.path.join(stage, "textures"), exist_ok=True)
        shutil.copy(os.path.join(tex, t + ".png"), os.path.join(stage, "textures", "drop.png"))
        rnd, x0, x9 = random.Random(3), max(L, -9), min(x1, 12)
        j["particles"] = []
        for i in range(64):                            # the engine's limit
            x, z = x0 + (x9 - x0) * (i % 16 + rnd.random()) / 16, -5 + 6 * (i // 16 + rnd.random()) / 4   # none near the camera
            aim = [round(v + rnd.uniform(-0.12, 0.12) * (t != "drops" or 0.3), 3) for v in way]
            j["particles"].append(dict(texture="textures/drop.png", position=[round(x, 2), round(height * rnd.uniform(0.8, 1.2), 2), round(z, 2)], direction=aim, speed=speed, size=size, rate=rate, life=life,
                                       burst=600, every=600, color=colour, blend="blend"))
    script = ["# Written by build_stage.py", "var back = 0", "var top1 = 0", "var top2 = 0", "var gone = 0", "var count = 0", "var t = 0"]
    if "second" in A:
        broken = [i for i, p in enumerate(P) if p["name"].split(".")[0] == "break_1"]
        if not broken:
            raise SystemExit("the breakable wall is missing from the model")
        script += ["top1 = max(top1, p1.health)", "top2 = max(top2, p2.health)", "back = p1.health >= top1 && p2.health >= top2 && p1.x > -0.85 && p1.x < 0.85 && p2.x > -0.85 && p2.x < 0.85",
                   "gone = max(gone * (1 - back), max(p1.x, p2.x) > %g)" % (R + 0.15), "count = (count + 1) * (gone > 0)", "when count > 0 && count < 2", "  play assets/crash.wav", "end"]
        script += ["part.%d.hidden = gone" % i for i in broken]
        from build_dojo import crash
        os.makedirs(os.path.join(stage, "assets"), exist_ok=True)
        crash(os.path.join(stage, "assets", "crash.wav"))
    if d.get("flicker"):                              # one sign with a loose contact
        i = next((i for i, p in enumerate(P) if p["name"].startswith(d["flicker"] + "_1")), None)
        if i is not None:
            script += ["t = t + 1", "part.%d.r = 1 - 0.7 * (sin(t * 0.9) * sin(t * 0.13) > 0.55)" % i, "part.%d.g = 1 - 0.7 * (sin(t * 0.9) * sin(t * 0.13) > 0.55)" % i, "part.%d.b = 1 - 0.7 * (sin(t * 0.9) * sin(t * 0.13) > 0.55)" % i]
    os.makedirs(os.path.join(stage, "plugins"), exist_ok=True)
    with open(os.path.join(stage, "plugins", "stage.fes"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(script) + "\n")
    j["plugins"] = ["plugins/stage.fes"]
    j["camera_occlusion"] = dict(enabled=True, margin=0.3, ground_height=0.05, fade_distance=0.3)


def people(name, j, stage):
    """Background people: <name>.glb with skeleton, skin, picture and one motion. Optional: who has no file is simply not there."""
    from pathlib import Path
    from creator.stage_glb_people import import_actor
    models, actors, cast = [], [], os.path.join(stage, "cast")
    for p in STAGES[name].get("people", []):
        path = find(name, p["name"], (".glb",))
        if not path:
            continue
        os.makedirs(cast, exist_ok=True)
        new = os.path.join(cast, p["name"])
        import_actor(Path(path), Path(new))
        with open(os.path.join(new, "actor.json"), encoding="utf-8") as f:
            a = json.load(f)
        for f in os.listdir(new):                      # the engine wants everybody's files side by side
            if f != "actor.json":
                shutil.move(os.path.join(new, f), os.path.join(cast, p["name"] + "-" + f))
        shutil.rmtree(new)
        text = json.dumps(a)
        for f in os.listdir(cast):
            if f.startswith(p["name"] + "-"):
                text = text.replace('"%s"' % f[len(p["name"]) + 1:], '"%s"' % f)
        with open(os.path.join(cast, p["name"] + ".json"), "w", encoding="utf-8") as f:
            f.write(text)
        if not a["clips"]:
            print("%s.glb has no motion: left out" % p["name"])
            continue
        end = max(t["times"][-1] for t in a["clips"][0]["tracks"])
        frames = max(1, round(end * 60))
        for i, (x, y, z, turn) in enumerate(p["places"]):
            actors.append(dict(model=len(models), position=[x, z, -y], yaw=math.radians(turn), clips=[dict(index=0, frames=frames)], loop_start=0, offset=(i * 37) % frames))
        models.append(p["name"] + ".json")
        print("%s: background person, %.1f s of motion, %d places" % (p["name"], end, len(p["places"])))
    if models:
        with open(os.path.join(cast, "cast.json"), "w", encoding="utf-8") as f:
            json.dump(dict(models=models, actors=actors), f)
        j["cast"] = "cast/cast.json"


def fingerprint(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def engine_photo(name, path):
    """What the engine itself draws, from the fight camera; what stands in front of the fighters is faded as in a match"""
    from PIL import Image
    view, ppm = os.path.join(OUT, "textures_" + name, "view.json"), os.path.join(OUT, "textures_" + name, "photo.ppm")
    with open(view, "w", encoding="utf-8") as f:
        json.dump(dict(stage=path, eye=[0, 1.5, 6.5], target=[0, 1.3, 0], fov_degrees=45, width=1280, height=720, fight_depth=6.5), f)
    if os.path.exists(ppm):
        os.remove(ppm)                                # the tool refuses to overwrite
    subprocess.run([os.path.join(FE, "Runtime", "Player", "render_stage.exe"), view, ppm], capture_output=True, timeout=60)
    if os.path.exists(ppm):
        Image.open(ppm).convert("RGB").resize((1280, 720)).save(os.path.join(OUT, "pictures", name + "_engine.jpg"), quality=88)
        os.remove(ppm)


def main(a):
    if not a or a[0] not in STAGES:
        raise SystemExit(__doc__ + "\nStages: " + ", ".join(STAGES))
    name = a[0]
    os.makedirs(folder(name), exist_ok=True)
    tex, blend, stage, pictures = os.path.join(OUT, "textures_" + name), os.path.join(OUT, name + ".blend"), os.path.join(OUT, name), os.path.join(OUT, "pictures")
    os.makedirs(tex, exist_ok=True)
    if "--pictures" in a:
        os.makedirs(pictures, exist_ok=True)
    stand_ins(name, STAGES[name], tex)
    sys.path.insert(0, os.path.join(FE, "Runtime", "engine", "editor", "python"))
    from creator import stage_blender
    from creator.stage_layout_data import validate_layout
    blender = os.environ.get("BLENDER") or stage_blender.find_blender()
    r = subprocess.run([str(blender), "--background", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--", "scene", name, tex, blend, pictures if "--pictures" in a else ""],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit((r.stdout + r.stderr)[-3000:])
    info = json.loads(next(q for q in r.stdout.splitlines() if q.startswith("REPORT "))[7:])
    print("\n".join(info["files"]) or "no finished models yet")
    print("still stand-ins: %s" % (", ".join(info["missing"]) or "none"))
    print("pictures missing: %s" % (", ".join(i["name"] for i in STAGES[name]["images"] if not find(name, i["name"], (".png", ".jpg", ".jpeg", ".webp"))) or "none"))
    print("layout: " + ("\n        ".join(layout(STAGES[name])) or "OK"))
    if "--check" in a:
        return
    if os.path.exists(stage):
        if not os.path.exists(os.path.join(stage, "plugins", "stage.fes")):
            raise SystemExit("%s exists and was not made by this tool" % stage)
        mark, sj = os.path.join(stage, "plugins", "built.txt"), os.path.join(stage, "stage.json")
        changed = os.path.exists(mark) and os.path.exists(sj) and open(mark).read() != fingerprint(sj)
        if changed:                                   # the editor saves the stage when you test it
            n = next(i for i in range(1, 999) if not os.path.exists("%s_edited_%d" % (stage, i)))
            shutil.move(stage, "%s_edited_%d" % (stage, n))
            print("this stage was changed in the editor; your version is now %s_edited_%d" % (name, n))
        else:
            shutil.rmtree(stage)
    stage_blender.import_blend(blend, blender=blender, output=stage, scale=1.0, name=STAGES[name]["title"], import_pbr=True)
    path = os.path.join(stage, "stage.json")
    with open(path, encoding="utf-8") as f:
        j = json.load(f)
    j["author"] = "fisharu"
    rules(name, j, tex, stage)
    people(name, j, stage)
    validate_layout(j["arena"], j["player_start"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(j, f, indent=1)
    with open(os.path.join(stage, "plugins", "built.txt"), "w") as f:
        f.write(fingerprint(path))
    r = subprocess.run([os.path.join(FE, "Runtime", "bin", "check_stage_bundle.exe"), path], capture_output=True, text=True)
    print("engine's check:", "OK" if not r.returncode else (r.stdout + r.stderr).strip())
    print("%d parts, %d corners -> %s" % (len(j["model"]["parts"]), j["model"]["vertices"], path))
    if "--pictures" in a and not r.returncode:
        engine_photo(name, path)
    raise SystemExit(r.returncode)


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1] == "scene":
        scene(*(sys.argv[sys.argv.index("--") + 2:] + [""])[:4])
    else:
        main(sys.argv[1:])
