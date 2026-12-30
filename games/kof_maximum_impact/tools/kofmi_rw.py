"""Shared: reads the game's model (.dff), texture (.txd) and animation (.anm) data (RenderWare 3). Not run by hand."""
import struct

import numpy as np

SCALE = 0.01                                    # 1 game unit = 1 cm; .glb files are in metres


class Bad(Exception):
    pass


def chunks(b, o, e):
    """(kind, start, size) of each chunk between o and e."""
    while o + 12 <= e:
        t, s = struct.unpack_from("<II", b, o)
        if o + 12 + s > e:
            return
        yield t, o + 12, s
        o += 12 + s


def child(b, o, s, kind, n=0):
    for t, p, q in chunks(b, o, o + s):
        if t == kind:
            if n == 0:
                return p, q
            n -= 1
    return None


# ---- model ---------------------------------------------------------------------------------------------------
def _frames(b, o, s):
    p, _ = child(b, o, s, 1)
    n = struct.unpack_from("<I", b, p)[0]
    out = []
    for i in range(n):
        f = struct.unpack_from("<12fi", b, p + 4 + 56 * i)
        out.append(dict(rot=np.array(f[:9], float).reshape(3, 3).T, pos=np.array(f[9:12], float), parent=f[12], name="", id=None, order=None))
    ext = [(q, z) for t, q, z in chunks(b, o, o + s) if t == 3]
    for f, (q, z) in zip(out, ext):
        for t, r, y in chunks(b, q, q + z):
            if t == 0x11F:                      # user data; the entry "name" holds the bone's name
                k = b[r:r + y].find(b"name\0")
                if k >= 0:
                    n = struct.unpack_from("<I", b, r + k + 13)[0]
                    f["name"] = b[r + k + 17:r + k + 17 + n].split(b"\0")[0].decode("shift_jis", "replace")
            elif t == 0x11E:
                _, f["id"], n = struct.unpack_from("<Iii", b, r)
                if n:
                    f["order"] = [struct.unpack_from("<ii", b, r + 20 + 12 * i)[0] for i in range(n)]
    return out


def _geometry(b, o, s):
    p, _ = child(b, o, s, 1)
    flags, nt, nv, nm = struct.unpack_from("<4I", b, p)
    if flags >> 24 & 1:
        raise Bad("geometry in the console's own format")
    p += 16
    g = dict(col=None, uv=None, nrm=None, joints=None, weights=None, inv=None, morphs=[])
    if flags & 8:
        g["col"] = np.frombuffer(b, "u1", 4 * nv, p).reshape(-1, 4)
        p += 4 * nv
    sets = flags >> 16 & 255 or (2 if flags & 0x80 else 1 if flags & 4 else 0)
    for i in range(sets):
        if i == 0:
            g["uv"] = np.frombuffer(b, "<f4", 2 * nv, p).reshape(-1, 2)
        p += 8 * nv
    t = np.frombuffer(b, "<u2", 4 * nt, p).reshape(-1, 4)       # second corner, first corner, material, third corner
    g["tris"], g["mat"] = t[:, [1, 0, 3]].astype(int), t[:, 2].astype(int)
    p += 8 * nt + 16
    hasv, hasn = struct.unpack_from("<II", b, p)
    p += 8
    if hasv:
        g["pos"] = np.frombuffer(b, "<f4", 3 * nv, p).reshape(-1, 3)
        p += 12 * nv
    if hasn:
        g["nrm"] = np.frombuffer(b, "<f4", 3 * nv, p).reshape(-1, 3)
    p, z = child(b, o, s, 8)
    g["textures"] = []
    for t, q, y in chunks(b, p, p + z):
        if t == 7:
            r = child(b, q, y, 6)
            name = None
            if r:
                a, c = child(b, r[0], r[1], 2)
                name = b[a:a + c].split(b"\0")[0].decode("ascii", "replace")
            g["textures"].append(dict(texture=name, color=tuple(b[child(b, q, y, 1)[0] + 4:][:4])))
    p, z = child(b, o, s, 3)
    for t, q, y in chunks(b, p, p + z):
        if t == 0x116:                          # skin
            nb, used, _ = struct.unpack_from("<BBB", b, q)
            r = q + 4 + used
            g["joints"] = np.frombuffer(b, "u1", 4 * nv, r).reshape(-1, 4)
            g["weights"] = np.frombuffer(b, "<f4", 4 * nv, r + 4 * nv).reshape(-1, 4)
            m = np.frombuffer(b, "<f4", 16 * nb, r + 20 * nv).reshape(-1, 4, 4).transpose(0, 2, 1).copy()
            m[:, 3] = [0, 0, 0, 1]              # the last row holds unused bytes
            g["inv"] = m
        elif t == 0x122:                        # small shape changes (face, hair)
            r = q + 4
            for _ in range(struct.unpack_from("<I", b, q)[0]):
                n = struct.unpack_from("<I", b, r)[0]
                g["morphs"].append(b[r + 4:r + 4 + n].split(b"\0")[0].decode("ascii", "replace"))
                break                           # what follows the first name is not read
    return g


def model(b):
    t, s = struct.unpack_from("<II", b, 0)
    if t != 0x10:
        raise Bad("not a model")
    fr = _frames(b, *child(b, 12, s, 0x0E))
    p, z = child(b, 12, s, 0x1A)
    geo = [_geometry(b, q, y) for t, q, y in chunks(b, p, p + z) if t == 0x0F]
    atoms = []
    for t, q, y in chunks(b, 12, 12 + s):
        if t == 0x14:
            a = struct.unpack_from("<3I", b, child(b, q, y, 1)[0])
            atoms.append((a[0], a[1], a[2]))    # frame, geometry, flags (4 = shown)
    return dict(frames=fr, geometry=geo, atomics=atoms)


def skeleton(m):
    """Bones in the order the animations use. rot and pos are local to the parent bone."""
    fr = m["frames"]
    order = next((f["order"] for f in fr if f["order"]), None)
    if not order:
        raise Bad("the model has no skeleton")
    at = {f["id"]: i for i, f in enumerate(fr) if f["id"] is not None}
    idx = [at[i] for i in order]
    out = []
    for i in idx:
        p, r, t = fr[i]["parent"], fr[i]["rot"], fr[i]["pos"]
        while p >= 0 and p not in idx:          # frames above the root bone
            r, t, p = fr[p]["rot"] @ r, fr[p]["rot"] @ t + fr[p]["pos"], fr[p]["parent"]
        out.append(dict(name=fr[i]["name"] or "bone_%d" % fr[i]["id"], rot=r, pos=t, parent=idx.index(p) if p >= 0 else -1, frame=i))
    return out


# ---- textures ------------------------------------------------------------------------------------------------
def _unswizzle8(d, w, h):
    y, x = np.mgrid[0:h, 0:w]
    block = (y & ~15) * w + (x & ~15) * 2
    swap = (((y + 2) >> 2) & 1) * 4
    row = (((y & ~3) >> 1) + (y & 1)) & 7
    col = row * w * 2 + ((x + swap) & 7) * 4
    byte = ((y >> 1) & 1) + ((x >> 2) & 2)
    return d[block + col + byte]


def _unswizzle4(d, w, h):
    """4-bit pictures are uploaded as 32-bit blocks; the page is 128 x 128."""
    raise Bad("4-bit swizzled picture %d x %d" % (w, h))


def textures(b):
    """{name: RGBA array}"""
    t, s = struct.unpack_from("<II", b, 0)
    if t != 0x16:
        raise Bad("not a texture file")
    out = {}
    for t, o, z in chunks(b, 12, 12 + s):
        if t != 0x15:
            continue
        p, q = child(b, o, z, 2)
        name = b[p:p + q].split(b"\0")[0].decode("ascii", "replace")
        p, q = child(b, o, z, 1, 1)
        h0, _ = child(b, p, q, 1)
        w, h, depth, fmt = struct.unpack_from("<4I", b, h0)
        texels, pal = struct.unpack_from("<II", b, h0 + 48)
        d, n = child(b, p, q, 1, 1)
        head = 80 if fmt & 0x20000 else 0       # upload commands in front of picture and palette
        raw = np.frombuffer(b, "u1", texels - head, d + head)
        if depth in (4, 8):
            lut = np.frombuffer(b, "u1", 4 * (1 << depth), d + texels + head).reshape(-1, 4).copy()
            if depth == 8:
                i = np.arange(256)
                lut = lut[(i & ~0x18) | ((i & 8) << 1) | ((i & 16) >> 1)]
            lut[:, 3] = np.minimum(lut[:, 3].astype(int) * 255 // 128, 255)
            if depth == 8:
                ix = _unswizzle8(raw, w, h) if head else raw[:w * h].reshape(h, w)
            elif head:
                ix = _unswizzle4(raw, w, h)
            else:
                ix = np.stack([raw & 15, raw >> 4], 1).reshape(-1)[:w * h].reshape(h, w)
            out[name] = lut[ix]
        elif depth == 32:
            px = raw[:4 * w * h].reshape(h, w, 4).copy()
            px[..., 3] = np.minimum(px[..., 3].astype(int) * 255 // 128, 255)
            out[name] = px
        else:
            raise Bad("%s has %d bits per pixel" % (name, depth))
    return out


# ---- animation -----------------------------------------------------------------------------------------------
def animation(b):
    """dict(duration in seconds, tracks = one (times, quaternions xyzw, positions) per bone)."""
    t, s, _, _, kind, n, _, duration = struct.unpack_from("<6IIf", b, 0)
    if t != 0x1B or kind != 1 or s != 20 + 36 * n:
        raise Bad("not an animation of the known kind")
    k = np.frombuffer(b, np.dtype([("t", "<f4"), ("q", "<f4", 4), ("p", "<f4", 3), ("prev", "<i4")]), n, 32)
    chain, tracks = {}, []
    for i in range(n):
        if int(k["prev"][i]) < 0:               # first key of a bone
            tracks.append([i])
            chain[i] = len(tracks) - 1
        else:
            j = int(k["prev"][i]) // 36       # place of this bone's key before this one
            if j not in chain:
                raise Bad("key %d has no key before it" % i)
            c = chain[i] = chain[j]
            tracks[c].append(i)
    return dict(duration=duration, tracks=[(k["t"][c].astype(float), k["q"][c].astype(float), k["p"][c].astype(float)) for c in tracks])
