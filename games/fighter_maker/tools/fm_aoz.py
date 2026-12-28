"""Fighter Maker (PlayStation): unpack the game's .AOZ archives.

    python fm_aoz.py list   FILE.AOZ
    python fm_aoz.py unpack FILE.AOZ <out folder>

Archive: 'Ls', 1 byte (2), 1 byte = number of entries, then 24 bytes an entry (16 name, u32 offset after the table, u32 real size).
Entry:   'L', 1 byte: low half 1, bit 7 = packed. Packed only: two marker bytes. Then the real size as 24 bits, highest byte first.
Packing: a Huffman tree (bit 1 = branch, bit 0 = 8-bit value, highest bit first) gives bytes; those are LZSS with a 4096-byte ring, start 0xFD8.
Read from the game's program (SLUS_006.41): archive 80030ea4, unpacker 800ad058.
"""
import os
import struct
import sys


def _huffman(data, pos):
    def bits():
        p = pos
        while True:
            b = data[p] if p < len(data) else 0
            p += 1
            for s in (7, 6, 5, 4, 3, 2, 1, 0):
                yield b >> s & 1
    nxt = bits().__next__

    def tree():
        if nxt():
            left = tree()
            return left, tree()
        v = 0
        for _ in range(8):
            v = v << 1 | nxt()
        return v
    root = tree()

    def byte():
        n = root
        while type(n) is tuple:
            n = n[nxt()]
        return n
    return byte


def decompress(d):
    if d[:1] != b"L" or d[1] & 15 != 1:
        raise ValueError("not a packed entry")
    packed, p = d[1] & 0x80, 2
    if packed:
        m1, m2 = d[2], d[3]
        p = 4
    size = d[p] << 16 | d[p + 1] << 8 | d[p + 2]
    p += 3
    if not packed:
        return bytes(d[p:p + size])
    long_run = m2 & 0x80 | ~m2 & 0x70
    byte, ring, r, out = _huffman(d, p), bytearray(4096), 0xFD8, bytearray()
    while len(out) < size:
        a = byte()
        if a == m1:
            b = byte()
            if b != m2:
                at = (b & 15) << 8 | byte()
                n = (byte() if b & 0xF0 == long_run else b >> 4 & 7) + 4
                for i in range(n):
                    c = ring[(at + i) & 4095]
                    out.append(c)
                    ring[r] = c
                    r = (r + 1) & 4095
                continue
        out.append(a)
        ring[r] = a
        r = (r + 1) & 4095
    return bytes(out[:size])


def entries(d):
    if d[:2] != b"Ls":
        raise SystemExit("not an .AOZ archive of this game")
    n = d[3]
    for i in range(n):
        name, off, size = struct.unpack_from("<16sII", d, 4 + 24 * i)
        yield name.split(b"\0")[0].decode("ascii", "replace").strip(), 4 + 24 * n + off, size


def unpack(d):
    """{name: bytes}"""
    out = {}
    for name, off, size in entries(d):
        out[name] = decompress(d[off:])
        if len(out[name]) != size:
            raise ValueError("%s: %d bytes, expected %d" % (name, len(out[name]), size))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("list", "unpack") or (a[0] == "unpack" and len(a) != 3):
        raise SystemExit(__doc__)
    raw = open(a[1], "rb").read()
    if a[0] == "list":
        for row in entries(raw):
            print("%-16s at %6d  %7d bytes" % row)
    else:
        os.makedirs(a[2], exist_ok=True)
        for k, v in unpack(raw).items():
            open(os.path.join(a[2], os.path.basename(k)), "wb").write(v)
            print(k, len(v))
