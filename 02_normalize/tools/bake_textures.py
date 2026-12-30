"""Bake Tekken 8 material instances into plain PBR textures (base colour, roughness, metallic, normal).

Tekken clothing ("MI_CH_ITM_*" parents) tints a grayscale base texture with an ID map:
  ID map channel R/G/B holds n levels (SplitNumberPerChannel), level k -> ID (base + k - 1)
  with base 1 for R, 5 for G, 9 for B.   colour = IDxx_Color (linear) * C (raw 0..1)
Hair ("M_Hair_Ver7"): colour = lerp(RootColor, TipColor, Root map), alpha = ADI red channel.
Normal maps from FModel are BC5 (RG only); blue is rebuilt.

    python bake_textures.py <texture root> <material json dir> <outdir>
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def srgb_to_lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb8(c):
    c = np.clip(c, 0, 1)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def load(root, name):
    for dp, _, fs in os.walk(root):
        if name + ".png" in fs:
            return np.array(Image.open(os.path.join(dp, name + ".png")).convert("RGBA"))
    raise FileNotFoundError(name)


def mi(path):
    d = json.load(open(path))
    d = d[0] if isinstance(d, list) else d
    if "Textures" in d:                          # FModel's material export: flat Textures / Colors tables
        short = lambda v: (v or {}).get("ObjectName", "").split("'")[1] if "'" in (v or {}).get("ObjectName", "") else None
        return {k: short(v) for k, v in d["Textures"].items()}, d.get("Colors", {})
    p = d.get("Properties", {})
    tex = {}
    for t in p.get("TextureParameterValues", []):
        v = t.get("ParameterValue")
        name = v.get("ObjectName", "") if isinstance(v, dict) else ""
        if "'" in name:
            name = name.split("'")[1].split(".")[-1]
        tex[t["ParameterInfo"]["Name"]] = name or None
    vec = {v["ParameterInfo"]["Name"]: v["ParameterValue"] for v in p.get("VectorParameterValues", [])}
    return tex, vec


def fix_normal(n):
    x = n[..., 0] / 127.5 - 1
    y = n[..., 1] / 127.5 - 1
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    out = n.copy()
    out[..., 2] = ((z + 1) * 127.5).astype(np.uint8)
    out[..., 3] = 255
    return out[..., :3]


def bake_itm(root, tex, vec):
    C = load(root, tex["BaseColor_A"])[..., 0].astype(np.float32) / 255.0      # grayscale detail (raw)
    try:   # shared solid maps such as T_CH_red_linear are not exported: everything is ID01
        ID = load(root, tex["ID_Map"]) if tex.get("ID_Map") else None
    except FileNotFoundError:
        ID = None
    split = vec.get("SplitNumberPerChannel", {"R": 1, "G": 0, "B": 0})
    default = vec.get("ID01_Color", {"R": .5, "G": .5, "B": .5})
    col = np.ones(C.shape + (3,), np.float32) * np.array([default["R"], default["G"], default["B"]], np.float32)
    if ID is not None and ID.shape[:2] == C.shape:
        for ch, key, base in ((0, "R", 1), (1, "G", 5), (2, "B", 9)):
            n = int(round(split.get(key, 0)))
            if n <= 0:
                continue
            lvl = np.rint(ID[..., ch].astype(np.float32) * n / 255.0).astype(int)
            for k in range(1, n + 1):
                c = vec.get("ID%02d_Color" % (base + k - 1))
                if c is None:
                    continue
                col[lvl == k] = (c["R"], c["G"], c["B"])
    albedo = col * C[..., None]
    out = {"base": lin_to_srgb8(albedo)}
    if tex.get("RMA_A"):
        rma = load(root, tex["RMA_A"])
        if rma.shape[:2] != C.shape:
            rma = np.array(Image.fromarray(rma).resize(C.shape[::-1]))
        out["rough"] = rma[..., 0]
        out["metal"] = rma[..., 1]
        ao = rma[..., 2].astype(np.float32) / 255.0
        out["base"] = lin_to_srgb8(albedo * (0.5 + 0.5 * ao[..., None]))
    n = tex.get("BaseNormal_A")
    if n:
        out["normal"] = fix_normal(load(root, n))
    return out


def hexcol(v):
    h = v.get("Hex", "FFFFFF")
    return srgb_to_lin(np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32))


def bake_hair(root, tex, vec):
    adi = load(root, tex["ADI Map"])
    r = load(root, tex["Root"])[..., 0].astype(np.float32) / 255.0
    if r.shape != adi.shape[:2]:
        r = np.array(Image.fromarray((r * 255).astype(np.uint8)).resize(adi.shape[1::-1])).astype(np.float32) / 255
    rootc, tipc = hexcol(vec["RootColor"]), hexcol(vec["TipColor"])
    t = (1 - r)[..., None]                       # root map: white at the root
    shade = 0.55 + 0.45 * (adi[..., 1].astype(np.float32) / 255.0)[..., None]
    col = (rootc * (1 - t) + tipc * t) * shade * 0.8
    rgba = np.dstack([lin_to_srgb8(col), adi[..., 0]])
    return {"base": rgba}


def param(path, group, name, default):
    d = json.load(open(path))
    return (d.get(group) or {}).get(name, default) if isinstance(d, dict) else default


IRIS_RADIUS = 0.16        # iris radius on the eyeball's UVs (about 6 mm on Paul's 13.7 mm eyeball)


def bake_eye(root, path, iris="T_CH_grf_eye_D", sclera="T_CH_eyesclerabase_C", size=1024):
    """Tekken's eye shader lays the iris over the white of the eye; the iris texture alone is all pupil."""
    white = srgb_to_lin(np.array(Image.fromarray(load(root, sclera)[..., :3]).resize((size, size))).astype(np.float32))
    c = param(path, "Colors", "ScleraTint", {"R": 1, "G": 1, "B": 1})
    white = white * np.array([c["R"], c["G"], c["B"]], np.float32)
    v, u = (np.mgrid[0:size, 0:size].astype(np.float32) + 0.5) / size - 0.5
    r = np.hypot(u, v)
    tex = srgb_to_lin(load(root, iris)[..., :3].astype(np.float32))
    k = tex.shape[0] / (2 * IRIS_RADIUS)
    x = np.clip((u + IRIS_RADIUS) * k, 0, tex.shape[1] - 1).astype(int)
    y = np.clip((v + IRIS_RADIUS) * k, 0, tex.shape[0] - 1).astype(int)
    a = np.clip((IRIS_RADIUS - r) / 0.02 + 0.5, 0, 1)[..., None]          # soft limbus
    return {"base": lin_to_srgb8(tex[y, x] * a + white * (1 - a))}


# materials whose cutout mask sits in another texture: material -> (texture, channel)
OPACITY = {"MI_CH_grf_bdu_red_dogi_bandage": ("T_CH_grf_bdu_red_dogi_bandage_OBD", 0)}

PLAIN = {   # material -> (base colour texture, normal texture)
    "MI_CH_grf_body_skin": ("T_CH_malebody_body_D_02", "T_CH_malebody_body_N_02"),
    "MI_CH_grf_arm_skin": ("T_CH_grf_arm_C", None),
    "MI_CH_grf_hand_skin": ("T_CH_malebody_hand_D_02", None),
    "MI_CH_grf_leg_skin": ("T_CH_malebody_leg_D_02", None),
    "MI_CH_grf_foot_skin": ("T_CH_malebody_foot_D_02", None),
    "MI_CH_grf_face_skin": ("T_CH_grf_fac_C", "T_CH_grf_fac_N"),
}
ITM = ["MI_CH_grf_bdu_red_dogi_chestplate", "MI_CH_grf_bdu_red_dogi_bandage", "MI_CH_grf_bdu_red_dogi_gloves_obi",
       "MI_CH_grf_bdl_red_dogi_pants", "MI_CH_grf_bdl_red_dogi_shoes"]
EYES = ["MI_CH_grf_eye_L", "MI_CH_grf_eye_R"]
HAIR = ["MI_CH_grf_har_1p_p", "MI_CH_grf_fah_1p", "MI_CH_grf_eyebrow"]


def main(root, mjson, outdir):
    os.makedirs(outdir, exist_ok=True)
    jsons = {}
    for dp, _, fs in os.walk(mjson):
        for f in fs:
            if f.endswith(".json"):
                jsons[f[:-5]] = os.path.join(dp, f)
    report = {}
    def save(mat, maps):
        files = {}
        for k, a in maps.items():
            fn = "%s_%s.png" % (mat.replace("MI_CH_", "T_FE_"), k)
            Image.fromarray(a).save(os.path.join(outdir, fn))
            files[k] = fn
        report[mat] = files
    for m in ITM:
        tex, vec = mi(jsons[m])
        maps = bake_itm(root, tex, vec)
        if m in OPACITY:
            name, ch = OPACITY[m]
            maps["base"] = np.dstack([maps["base"], load(root, name)[..., ch]])
        save(m, maps)
    for m in EYES:
        save(m, bake_eye(root, jsons[m]))
    for m in HAIR:
        tex, vec = mi(jsons[m]); save(m, bake_hair(root, tex, vec))
    for m, (b, n) in PLAIN.items():
        maps = {"base": load(root, b)[..., :3]}
        if n:
            maps["normal"] = fix_normal(load(root, n))
        save(m, maps)
    json.dump(report, open(os.path.join(outdir, "materials.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
