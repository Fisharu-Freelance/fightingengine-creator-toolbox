"""Read Tekken 8 .motbin (index format written by Polaris_TKDataModEditor's extractor).

Covers moves (names, timing, hitboxes, transition), cancels and requirements.
Layout and the per-field XOR scrambling follow the editor's MotbinData.cpp.
"""
import struct

BASE = 0x318
XOR = [0x964F5B9E, 0xD88448A2, 0xA84B71E0, 0xA27D5221, 0x9B81329F, 0xADFB76C8, 0x7DEF1F1C, 0x7EE2BC2C]
MOVE_SIZE = 0x448
CANCEL_SIZE = 0x28
REQ_SIZE = 0x14


def _u16(d, o): return struct.unpack_from("<H", d, o)[0]
def _i16(d, o): return struct.unpack_from("<h", d, o)[0]
def _u32(d, o): return struct.unpack_from("<I", d, o)[0]
def _i32(d, o): return struct.unpack_from("<i", d, o)[0]
def _u64(d, o): return struct.unpack_from("<Q", d, o)[0]


class Motbin:
    def __init__(self, path):
        self.d = open(path, "rb").read()
        d = self.d
        self.block = lambda ptr_off: _u64(d, ptr_off) + BASE
        self.count = lambda cnt_off: _u64(d, cnt_off)
        self.moves_off, self.n_moves = self.block(0x230), self.count(0x238)
        self.cancel_off, self.n_cancels = self.block(0x1D0), self.count(0x1D8)
        self.gcancel_off, self.n_gcancels = self.block(0x1E0), self.count(0x1E8)
        self.req_off, self.n_reqs = self.block(0x180), self.count(0x188)
        self.hitcond_off, self.n_hitconds = self.block(0x190), self.count(0x198)

    def _dec(self, base, field, idx):
        slot = idx % 8
        return _u32(self.d, base + field + slot * 4) ^ XOR[slot]

    def move(self, i):
        d, b = self.d, self.moves_off + i * MOVE_SIZE
        hb = []
        for k in range(8):
            o = b + 0x160 + k * 0x30
            s, e = _u32(d, o), _u32(d, o + 4)
            if s or e:
                hb.append({"start": s, "last": e, "location": hex(_u32(d, o + 8))})
        return {
            "index": i,
            "name_key": self._dec(b, 0x00, i),
            "anim_key": self._dec(b, 0x20, i),
            "vuln": self._dec(b, 0x58, i),
            "hitlevel": self._dec(b, 0x78, i),
            "cancel_idx": _u64(d, b + 0x98),
            "transition": _u16(d, b + 0xCC),
            "hitcond_idx": _u64(d, b + 0x110),
            "anim_len": _i32(d, b + 0x120),
            "airborne": (_u32(d, b + 0x124), _u32(d, b + 0x128)),
            "startup": _u32(d, b + 0x158),
            "recovery": _u32(d, b + 0x15C),
            "hitboxes": hb,
        }

    def cancels(self, start, group=False):
        """Yield the cancel list beginning at index start (ends at move_id 0x8000)."""
        d = self.d
        off, n = (self.gcancel_off, self.n_gcancels) if group else (self.cancel_off, self.n_cancels)
        i = start
        while 0 <= i < n:
            o = off + i * CANCEL_SIZE
            c = {
                "i": i,
                "command": _u64(d, o),
                "req_idx": _u64(d, o + 8),
                "window": (_u32(d, o + 0x18), _u32(d, o + 0x1C)),
                "start_frame": _u32(d, o + 0x20),
                "move_id": _u16(d, o + 0x24),
                "option": _u16(d, o + 0x26),
            }
            if c["command"] == (0x8013 if group else 0x8000):  # list end
                break
            yield c
            if c["move_id"] == 0x8000:
                break
            i += 1

    def requirements(self, start):
        d, i = self.d, start
        out = []
        while 0 <= i < self.n_reqs:
            o = self.req_off + i * REQ_SIZE
            r = struct.unpack_from("<5I", d, o)
            out.append(r)
            if r[0] == 1100:
                break
            i += 1
        return out

    def hit_damage(self, start):
        """First hit condition's damage for a move (0 if none)."""
        if start == 0xFFFFFFFFFFFFFFFF or start >= self.n_hitconds:
            return None
        o = self.hitcond_off + start * 0x18
        return _u32(self.d, o + 8)


DIRS = {0x2: "d/b", 0x4: "d", 0x8: "d/f", 0x10: "b", 0x20: "n", 0x40: "f", 0x80: "u/b", 0x100: "u", 0x200: "u/f"}


def input_sequences(mb):
    """Return list of sequences: each = list of (dir_bits, button_bits)."""
    d = mb.d
    so, sn = mb.block(0x250), mb.count(0x250 + 8)
    io = mb.block(0x260)
    seqs = []
    for i in range(sn):
        o = so + i * 0x10
        amount = _u16(d, o + 2)
        start = _u64(d, o + 8)
        seq = []
        for k in range(amount):
            c = _u64(d, io + (start + k) * 8)
            seq.append((c & 0xFFFFFFFF, (c >> 32) & 0xFFFFFFFF))
        seqs.append({"window": _u16(d, o), "inputs": seq})
    return seqs


def label(dir_bits, btn_bits):
    ds = [v for b, v in DIRS.items() if dir_bits & b]
    bt = [str(n) for b, n in ((1, 1), (2, 2), (4, 3), (8, 4)) if btn_bits & b]
    s = "/".join(ds)
    if bt:
        s += ("+" if s else "") + "+".join(bt)
    return s or "-"


EXTRAPROP_SIZE = 0x28
HAND_POSE_IDS = {0x860A: "both", 0x860B: "left", 0x860C: "right", 0x860E: "default"}
HAND_ANIM_IDS = {0x860F: "both", 0x8610: "left", 0x8611: "right"}


def extraprops(mb, move_idx):
    """Extra properties of a move (frame, id, value), until the 0 / list-end entry."""
    d = mb.d
    base, n = mb.block(0x200), mb.count(0x208)
    i = _u64(d, mb.moves_off + move_idx * MOVE_SIZE + 0x138)
    out = []
    while 0 <= i < n:
        o = base + i * EXTRAPROP_SIZE
        frame, pid, val = _u32(d, o), _u32(d, o + 0x10), _u32(d, o + 0x14)
        if pid == 0 and frame == 0:
            break
        out.append({"frame": frame, "id": pid, "value": val, "req": _u64(d, o + 8)})
        i += 1
        if len(out) > 400:
            break
    return out
