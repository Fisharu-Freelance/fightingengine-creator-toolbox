"""Minimal UEFormat (.uemodel) reader: header + bone list. Needs the package zstandard, which Blender's own Python has.

    python uemodel.py <file.uemodel>                    prints the bones
    python uemodel.py <file.uemodel> <skeleton.json>    writes the skeleton file the clip tools need
"""
import struct, sys
import zstandard

def fstr(d, o):
    n = struct.unpack_from('<i', d, o)[0]; o += 4
    return d[o:o+n].decode('utf-8', 'replace'), o + n

def load(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'UEFORMAT', d[:8]
    o = 8
    ident, o = fstr(d, o)
    ver = d[o]; o += 1
    name, o = fstr(d, o)
    path = None
    if ver >= 10:
        path, o = fstr(d, o)
    compressed = d[o]; o += 1
    body = d[o:]
    if compressed:
        ctype, o2 = fstr(d, o)
        usize, csize = struct.unpack_from('<ii', d, o2); o2 += 8
        raw = d[o2:o2+csize]
        if 'ZSTD' in ctype.upper():
            body = zstandard.ZstdDecompressor().decompress(raw, max_output_size=usize)
        else:
            raise ValueError('compression ' + ctype)
    return {'ident': ident, 'version': ver, 'name': name, 'body': body}

def sections(b, o=0, end=None):
    end = len(b) if end is None else end
    while o < end:
        name, o = fstr(b, o)
        count, size = struct.unpack_from('<ii', b, o); o += 8
        yield name, count, b[o:o+size], o
        o += size

def bones(path):
    m = load(path)
    b = m['body']
    i = b.find(b'\x05\x00\x00\x00BONES')
    if i < 0:
        return m, []
    o = i + 4 + 5
    size, count = struct.unpack_from('<ii', b, o); o += 8
    out = []
    for _ in range(count):
        n, o = fstr(b, o)
        parent = struct.unpack_from('<i', b, o)[0]; o += 4
        pos = struct.unpack_from('<3f', b, o); o += 12
        rot = struct.unpack_from('<4f', b, o); o += 16
        scl = struct.unpack_from('<3f', b, o); o += 12
        out.append({'name': n, 'parent': parent, 'pos': pos, 'rot': rot, 'scale': scl})
    return m, out

if __name__ == '__main__':
    m, bs = bones(sys.argv[1])
    print(m['ident'], m['version'], m['name'], 'bones', len(bs))
    if len(sys.argv) > 2:
        import json
        json.dump([{k: b[k] for k in ('name', 'parent', 'pos', 'rot')} for b in bs], open(sys.argv[2], 'w'))
        print('wrote', sys.argv[2])
    else:
        for i, b in enumerate(bs[:80]):
            print(i, b['name'], b['parent'])
