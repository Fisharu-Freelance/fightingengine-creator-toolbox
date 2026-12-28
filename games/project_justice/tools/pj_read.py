"""Project Justice / Rival Schools 2 (Dreamcast, Europe): reads the disc image. See games/project_justice/format.md.

    python pj_read.py list    "<...(Track 3).bin>"                 files on the disc
    python pj_read.py moves   "<...(Track 3).bin>"                 move names, in the order of the fighters
    python pj_read.py hits    "<...(Track 3).bin>" 0               raw hit records of fighter record 0
    python pj_read.py preview "<...(Track 3).bin>" out.png 0 11 22 picture of fighters by number (0-24 = NAMES)
"""
import math
import os
import re
import struct
import sys
import zlib

import numpy as np

NAMES = "Batsu Hinata Kyosuke Shoma Natsu Roberto Roy Tiffany Boman Edge Akira Gan Hideo Kyoko Kurow Hyo P-Akira Iincyo Daigo Hayato Ran Nagare Zaki Momo Yurika".split()
START = 45000            # track 3 of a GD-ROM begins at this sector
PROGRAM = 0x0C010000     # 1ST_READ.BIN is loaded here


class Disc:
    def __init__(self, track3):
        self.f = open(track3, "rb")
        root = self.sectors(START + 16)[156:]
        self.files = dict(self.walk(*struct.unpack_from("<I4xI", root, 2)))

    def sectors(self, lba, n=1):
        self.f.seek((lba - START) * 2352)
        b = self.f.read(2352 * n)
        return b"".join(b[i * 2352 + 16:i * 2352 + 2064] for i in range(n))

    def read(self, lba, size):
        return self.sectors(lba, (size + 2047) // 2048)[:size]

    def walk(self, lba, size, path=""):
        d, p = self.read(lba, size), 0
        while p < len(d):
            if not d[p]:
                p = (p // 2048 + 1) * 2048
                continue
            at, size = struct.unpack_from("<I4xI", d, p + 2)
            name = d[p + 33:p + 33 + d[p + 32]]
            if name not in (b"\0", b"\1"):
                name = path + name.decode("latin1").split(";")[0]
                if d[p + 25] & 2:
                    yield from self.walk(at, size, name + "/")
                else:
                    yield name, (at, size)
            p += d[p]

    def file(self, name):
        return self.read(*self.files[name])

    def entry(self, archive, i):
        """File number i of an AFS archive"""
        lba, _ = self.files[archive]
        at, size = struct.unpack_from("<II", self.read(lba, 16 + 8 * i), 8 + 8 * i)
        return self.read(lba + at // 2048, size)


def unpack(b,p=0,cap=8<<20):
    o=bytearray(); n=len(b)
    while p+2<=n and len(o)<cap:
        fl=b[p]|b[p+1]<<8; p+=2
        for k in range(16):
            if p+2>n: return bytes(o),p,False
            u=b[p]|b[p+1]<<8; p+=2
            if not fl>>(15-k)&1: o+=u.to_bytes(2,"little"); continue
            c=u>>11; d=u&0x7ff
            if c==0: c=b[p]|b[p+1]<<8; p+=2
            if c==0 and d==0: return bytes(o),p,True
            if d==0: o+=b"\0"*(2*c)
            else:
                s=len(o)-2*d
                if s<0: return bytes(o),p,False
                for i in range(2*c): o.append(o[s+i])
    return bytes(o),p,False


def nl(b,o):
    tris=[]; p=o+0x18; vs={}
    while p+0x50<=len(b) and struct.unpack_from("<I",b,p)[0]:
        sh=struct.unpack_from("<i",b,p+0x14)[0]; tex=struct.unpack_from("<I",b,p+0x10)[0]; sz=struct.unpack_from("<I",b,p+0x4c)[0]; q=p+0x50; end=q+sz
        while q<end:
            ft,c=struct.unpack_from("<II",b,q); q+=8; t=ft>>3&1; ids=[]
            for _ in range(c*3 if t else c):
                w=struct.unpack_from("<I",b,q)[0]
                if 0x5FF00000<=w<=0x5FFFFFFF: k=q+8+struct.unpack_from("<i",b,q+4)[0]; q+=8
                else: k=q; vs[k]=struct.unpack_from("<3f",b,q); q+={-3:32,-2:56}.get(sh,32)
                ids.append(k)
            tris+=[tuple(ids[i:i+3]) for i in range(0,len(ids),3)] if t else [tuple(ids[i:i+3]) for i in range(len(ids)-2)]
        p=end
    return vs,tris


def mat(p,a,s):
    r=[v*2*math.pi/65536 for v in a]; c=[math.cos(v) for v in r]; n=[math.sin(v) for v in r]
    X=np.array([[1,0,0],[0,c[0],-n[0]],[0,n[0],c[0]]]);Y=np.array([[c[1],0,n[1]],[0,1,0],[-n[1],0,c[1]]]);Z=np.array([[c[2],-n[2],0],[n[2],c[2],0],[0,0,1]])
    M=np.eye(4); M[:3,:3]=Z @ Y @ X @ np.diag(s); M[:3,3]=p; return M


def load(b):
    """Unpacked model file -> triangles, nodes (depth, address, place, turn, has a shape), number of nodes, number of roots"""
    t=[v for v in struct.unpack_from("<32I",b,0) if v>1]; nodes=t[1:]; T=[]; info=[]
    child={}
    for o in nodes:
        w=struct.unpack_from("<2I3f3i3f2I",b,o); child[o]=w
    kids={w[11] for w in child.values()}|{w[12] for w in child.values()}
    roots=[o for o in nodes if o not in kids]; seen=set()
    def go(o,M,d):
        while o and o in child and o not in seen:
            seen.add(o); w=child[o]; m=M @ mat(w[2:5],w[5:8],w[8:11])
            if w[1]:
                vs,tr=nl(b,w[1]); q={k:(m @ np.array([*v,1]))[:3] for k,v in vs.items()}
                T.extend([(q[a],q[c],q[e]) for a,c,e in tr if a in q and c in q and e in q])
            info.append((d,hex(o),[round(v,1) for v in w[2:5]],w[5:8],bool(w[1]))); go(w[11],m,d+1); o=w[12]
    for r in roots: go(r,np.eye(4),0)
    return np.array(T),info,len(nodes),len(roots)


def draw(T,W=230,H=330,view=0):
    P=T.reshape(-1,3).copy()
    if view: P=P[:,[2,1,0]]
    T=P.reshape(-1,3,3); lo,hi=P.min(0),P.max(0); s=min((W-16)/(hi[0]-lo[0]+1e-6),(H-16)/max(hi[1]-lo[1],1e-6)); im=np.full((H,W),250,np.uint8); z=np.full((H,W),-1e9)
    for t in T:
        n=np.cross(t[1]-t[0],t[2]-t[0]); l=np.linalg.norm(n)
        if l<1e-9: continue
        g=60+int(170*abs(n[2]/l*.8+n[1]/l*.4)); q=np.c_[(t[:,0]-(lo[0]+hi[0])/2)*s+W/2,H-8-(t[:,1]-lo[1])*s]
        x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int); xs,ys=np.meshgrid(range(max(x0,0),min(x1+1,W)),range(max(y0,0),min(y1+1,H)))
        d=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
        if abs(d)<1e-9 or not xs.size: continue
        u=((xs-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(ys-q[0,1]))/d; v=((q[1,0]-q[0,0])*(ys-q[0,1])-(xs-q[0,0])*(q[1,1]-q[0,1]))/d
        k=(u>=-.01)&(v>=-.01)&(u+v<=1.01); zz=t[0,2]+u*(t[1,2]-t[0,2])+v*(t[2,2]-t[0,2]); k&=zz>z[ys,xs]
        z[ys[k],xs[k]]=zz[k]; im[ys[k],xs[k]]=min(g,255)
    return im


def png(path, im):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + r.tobytes() for r in im)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", im.shape[1], im.shape[0], 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def records(x):
    """Places of the fighters' records in the program; +12 commands, +16 and +20 sizes, +24 hits"""
    return [p for p in range(0x1A0000, 0x2A0000, 4) if struct.unpack_from("<I", x, p)[0] == 0x40004 and struct.unpack_from("<I", x, p + 8)[0] == 0x0C0E52DC]


def main(a):
    if len(a) < 2:
        raise SystemExit(__doc__)
    disc = Disc(a[1])
    if a[0] == "list":
        for n, (_, size) in disc.files.items():
            print("%12d  %s" % (size, n))
    elif a[0] == "moves":
        x = disc.file("1ST_READ.BIN")
        part = x[x.find(b"Guts Bullet\0"):x.find(b"libintr")]
        print("\n".join(m.group().decode("cp932", "replace") for m in re.finditer(rb"(?:[\x20-\x7e]|\x81[\x40-\xfc]){4,}", part)))
    elif a[0] == "hits":
        x = disc.file("1ST_READ.BIN")
        p = struct.unpack_from("<I", x, records(x)[int(a[2])] + 24)[0] - PROGRAM + 24
        while x[p + 1] and x[p + 1] <= 60 and x[p] < 90:
            print("first frame %3d  frames %2d  damage %3d  " % tuple(x[p:p + 3]), x[p:p + 24].hex(" "))
            p += 24
    elif a[0] == "preview":
        ims = []
        for i in map(int, a[3:]):
            tris, _, nodes, _ = load(unpack(disc.entry("UPLMDL.AFS", i))[0])
            print(i, NAMES[i] if i < 25 else "", "| parts", nodes, "| triangles", len(tris))
            ims.append(draw(tris))
        while len(ims) % 7 and len(ims) > 7:
            ims.append(np.full_like(ims[0], 250))
        png(a[2], np.vstack([np.hstack(ims[k:k + 7]) for k in range(0, len(ims), 7)]))
        print("written", a[2])


if __name__ == "__main__":
    main(sys.argv[1:])
