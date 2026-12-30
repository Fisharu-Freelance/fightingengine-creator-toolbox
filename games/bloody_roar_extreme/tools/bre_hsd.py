"""Helper: reads the game's model archives (.dat, HAL 'sysdolphin' format, Xbox byte order) and bone tables (.jcv).
Not run by hand."""
import bisect
import os
import struct

import numpy as np

from bre_common import Problem, need_file, role_name


class GameCubeModel(Problem):
    pass


class Dat:
    """A .dat archive: a data block plus the list of places in it that hold pointers."""

    def __init__(self, path):
        with open(need_file(path, "model file"), "rb") as f:
            b = f.read()
        size = struct.unpack_from("<I", b, 0)[0] if len(b) > 32 else -1
        if size != len(b):
            if len(b) > 32 and struct.unpack_from(">I", b, 0)[0] == len(b):
                raise GameCubeModel("%s is a leftover GameCube model (other byte order); the Xbox game cannot use it either" % os.path.basename(path))
            raise Problem("%s is not a model file of this game" % os.path.basename(path))
        _, dsize, nrel, nroot, _ = struct.unpack_from("<5I", b, 0)
        self.d = b[32:32 + dsize]
        self.rel = set(struct.unpack_from("<%dI" % nrel, b, 32 + dsize))
        self.root = struct.unpack_from("<I", b, 32 + dsize + 4 * nrel)[0]
        self._ends = sorted({self.u32(x) for x in self.rel} | {self.root, dsize})

    def u32(self, o):
        return struct.unpack_from("<I", self.d, o)[0]

    def ptr(self, o):
        return self.u32(o) if o in self.rel else None

    def f(self, o, n):
        return struct.unpack_from("<%df" % n, self.d, o)

    def end(self, o):
        return self._ends[bisect.bisect_right(self._ends, o)]


def euler(r):
    (cx, cy, cz), (sx, sy, sz) = np.cos(r), np.sin(r)
    x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return z @ y @ x


def quat(m):
    """Rotation matrix -> quaternion x, y, z, w."""
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def jcv(path):
    """Role number -> joint number (-1: this fighter has no such joint)."""
    with open(need_file(path, "bone table"), "rb") as f:
        b = f.read()
    o = struct.unpack_from("<I", b, 8)[0]
    n = struct.unpack_from("<H", b, o)[0]
    return struct.unpack_from("<%dh" % n, b, o + 2)


def joints(x, roles):
    """List of joints: parent, rest rotation/scale/translation, rest world, bind world, name."""
    names = {}
    for r, j in enumerate(roles):
        if j >= 0:
            names.setdefault(j, role_name(r))
    out = []

    def go(o, par):
        while o is not None:
            i = len(out)
            rot, scl, pos = euler(x.f(o + 0x14, 3)), np.array(x.f(o + 0x20, 3)), np.array(x.f(o + 0x2C, 3))
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = rot * scl, pos
            world = m if par < 0 else out[par]["world"] @ m
            ib = x.ptr(o + 0x38)
            bind = None
            if ib is not None:
                bind = np.linalg.inv(np.vstack([np.array(x.f(ib, 12)).reshape(3, 4), [0, 0, 0, 1]]))
            elif par >= 0:                                   # no bind matrix stored: follow the parent
                bind = out[par]["bind"] @ m
            out.append(dict(o=o, parent=par, flags=x.u32(o + 4), rot=rot, scale=scl, pos=pos, world=world,
                            bind=world if bind is None else bind, stored=ib is not None, mesh=x.ptr(o + 0x10),
                            constrained=x.ptr(o + 0x3C) is not None, name=names.get(i, "Joint_%03d" % i)))
            child = x.ptr(o + 8)
            if child is not None:
                go(child, i)
            o = x.ptr(o + 12)

    go(x.ptr(x.ptr(x.ptr(x.root))), -1)
    return out
