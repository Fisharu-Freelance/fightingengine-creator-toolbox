"""Decode Tekken 8 animation containers (.anmbin) and PANM animations.

Ported from Polaris_TKDataModEditor (src/moveset/preview/PanmParser.cpp,
src/moveset/data/AnmbinData.cpp). Works on files the editor extracted from
the running game; any decryption or access step remains local to the user's setup.

    python tk8anim.py moveset.anmbin --list
    python tk8anim.py moveset.anmbin --dump 0 --out anim0.json
"""
import json
import math
import struct
import sys

CATEGORY_NAMES = ["Fullbody", "Hand", "Facial", "Swing", "Camera", "Extra"]


def _u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def _u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def _f32(d, o):
    return struct.unpack_from("<f", d, o)[0]


def _sample(d, o):
    v = struct.unpack_from("<10f", d, o)
    return {"s": v[0:3], "q": v[3:7], "p": v[7:10]}  # q = (x, y, z, w); p in cm


class BitReader:
    def __init__(self, data, start):
        self.d, self.pos, self.bit = data, start, 0

    def read(self, n):
        value = 0
        for i in range(n):
            by = self.pos + (self.bit >> 3)
            if by < len(self.d):
                value |= ((self.d[by] >> (self.bit & 7)) & 1) << i
            self.bit += 1
        return value


def _parse_kef(d, c, frames):
    if c + 16 > len(d) or _u16(d, c) != 0x0004:
        return None
    mode = _u16(d, c + 2)
    bits_per_frame = _u16(d, c + 6)
    bs_rel = _u32(d, c + 8)
    if bs_rel < 44:
        return None
    base_off = bs_rel - 44
    ntracks = (base_off - 0x10) // 16 if base_off > 0x10 else 0
    if not 0 < ntracks <= 11:
        return None
    ch = []
    for t in range(ntracks):
        o = c + 0x10 + t * 16
        mn, mx, bits = _f32(d, o), _f32(d, o + 4), _u32(d, o + 8)
        if mx == mn or bits > 32:
            bits = 0
        ch.append((mn, mx, bits))
    base = list(struct.unpack_from("<11f", d, c + base_off))
    root = mode == 0x000A
    has_qw = (not root) and ntracks > 6 and ch[6][2] > 0
    sign_bit = bits_per_frame == sum(b for _, _, b in ch) + 1
    br = BitReader(d, c + bs_rel)
    out = []
    for _ in range(frames):
        comp = base[:]
        for t, (mn, mx, bits) in enumerate(ch):
            if bits:
                raw = br.read(bits)
                val = mn + (raw / float((1 << bits) - 1)) * (mx - mn)
                comp[t + 1 if (root and t >= 6) else t] = val
        qx, qy, qz = comp[3], comp[4], comp[5]
        if has_qw:
            qw = comp[6]
        else:
            if sign_bit:
                sign = -1.0 if br.read(1) else 1.0
            else:
                sign = 1.0 if base[6] >= 0 else -1.0
            qw = sign * math.sqrt(max(0.0, 1.0 - (qx * qx + qy * qy + qz * qz)))
        out.append({"s": tuple(comp[0:3]), "q": (qx, qy, qz, qw), "p": tuple(comp[7:10])})
    return out


def parse_panm(d):
    """Return {'frames': n, 'bones': {name: [samples]}, 'skipped': [names]}."""
    if len(d) < 0xA0 or d[4:8] != b"PANM":
        raise ValueError("not a PANM record")
    total = _u32(d, 0x40)
    first_c = _u32(d, 0x50)
    nbones = _u32(d, 0x94)
    bones, skipped = {}, []
    for i in range(nbones):
        ea = 0x98 + i * 4
        a = ea + _u32(d, ea)
        eb = a + 0x10
        b = eb + _u32(d, eb) - 8
        nl = _u32(d, a + 0x14)
        name = d[a + 0x18:a + 0x18 + nl].rstrip(b"\0").decode("ascii", "replace")
        ind, flag, nf = _u32(d, b + 0x0C), _u32(d, b + 0x14), _u32(d, b + 0x18) or 1
        if ind == 0x20:
            c = first_c
        elif ind == 0x24:
            c = first_c + _u32(d, b + 0x20)
        else:
            skipped.append((name, hex(ind)))
            continue
        if flag == 1:
            track = [_sample(d, c + f * 44) for f in range(nf) if c + f * 44 + 44 <= len(d)]
        elif flag == 2:
            track = [_sample(d, c)] * nf
        elif flag == 3:
            track = _parse_kef(d, c, nf)
        else:
            track = None
        if track:
            bones[name] = track
        else:
            skipped.append((name, "flag%d" % flag))
    return {"frames": total, "bones": bones, "skipped": skipped}


class Anmbin:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.d = f.read()
        d = self.d
        self.pool_counts = struct.unpack_from("<6I", d, 0x04)
        self.move_counts = struct.unpack_from("<6I", d, 0x1C)
        self.pool_offsets = struct.unpack_from("<6Q", d, 0x38)
        self.move_offsets = struct.unpack_from("<6Q", d, 0x68)

    def entry(self, cat, i):
        o = self.pool_offsets[cat] + i * 0x38
        key, ptr = struct.unpack_from("<QQ", self.d, o)
        return key & 0xFFFFFFFF, ptr

    def move_hash(self, cat, move):
        return _u32(self.d, self.move_offsets[cat] + move * 4)

    def panm_bytes(self, cat, i):
        _, ptr = self.entry(cat, i)
        d = self.d
        for start in (ptr, ptr + 4):
            if d[start + 4:start + 8] == b"PANM":
                size = _u32(d, start - 4) if start >= 4 else 0
                if not 0 < size < (64 << 20):
                    size = min(len(d) - start, 8 << 20)
                return d[start:start + size]
        return None

    def animation(self, cat, i):
        b = self.panm_bytes(cat, i)
        return parse_panm(b) if b else None


def main(argv):
    a = Anmbin(argv[1])
    if "--list" in argv:
        for c, n in enumerate(CATEGORY_NAMES):
            print(n, "animations:", a.pool_counts[c], "move refs:", a.move_counts[c])
    if "--dump" in argv:
        idx = int(argv[argv.index("--dump") + 1])
        anim = a.animation(0, idx)
        out = argv[argv.index("--out") + 1] if "--out" in argv else None
        if out:
            with open(out, "w") as f:
                json.dump(anim, f)
        print("frames", anim["frames"], "bones", len(anim["bones"]), "skipped", anim["skipped"])


if __name__ == "__main__":
    main(sys.argv)
