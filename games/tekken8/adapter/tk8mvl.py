"""Read a Tekken 8 .mvl (MVLT) move list: rows, text keys, JP names, demo inputs."""
import struct, sys, json
KIND = {0x00:"move",0x08:"category",0x0A:"combo",0x0E:"table",0x0F:"indexed",0x10:"key_moves",
        0x11:"assist",0x12:"practiceA",0x13:"practiceB",0x14:"special_style",0x15:"throws"}
def u32(d,o): return struct.unpack_from('<I',d,o)[0]
def u16(d,o): return struct.unpack_from('<H',d,o)[0]
def i16(d,o): return struct.unpack_from('<h',d,o)[0]
def label(dirs, btns):
    s=[]; 
    for i,n in enumerate("UFDB"):
        if dirs & (0x10<<i): s.append(n)
    out="/".join(s)
    b=[n for i,n in ((3,"1"),(0,"2"),(2,"3"),(1,"4")) if btns & (0x10<<i)]
    if b: out = (out+"+" if out else "") + "+".join(b)
    return out or "N"
def load(path):
    d=open(path,'rb').read(); assert d[:4]==b'MVLT'
    nd,np_,base,od,op,oi=u32(d,8),u32(d,12),u32(d,16),u32(d,20),u32(d,24),u32(d,28)
    o5 = u32(d,0x20) if base>=0x28 else 0
    o6 = u32(d,0x24) if base>=0x28 else 0
    inEnd = o5 or o6 or len(d)
    pool=d[base:od]
    def text(off):
        if off==0xFFFFFFFF or off>=len(pool): return ""
        e=pool.find(b'\0',off); raw=pool[off:e]
        for enc in ('utf-8','shift_jis','cp932'):
            try: return raw.decode(enc)
            except Exception: pass
        return raw.decode('latin-1')
    inputs=[d[oi+i*4:oi+i*4+4] for i in range((inEnd-oi)//4)]
    plays=[]
    for i in range(np_):
        p=d[op+i*24:op+i*24+24]; cnt=u16(p,0x0E); st=u32(p,0x10)
        seq=[]
        for k in range(cnt):
            if st+k < len(inputs):
                a,b,fr,hl=inputs[st+k]; seq.append((label(a,b),fr,hl))
        plays.append(seq)
    rows=[]
    for i in range(nd):
        r=d[od+i*372:od+i*372+372]
        slots=[text(u32(r,s*4)) for s in range(16)]
        pid,pc,kind=i16(r,0x44),i16(r,0x46),u16(r,0x48)
        demo = plays[pid] if 0<=pid<len(plays) else []
        # command = highlighted inputs (hl!=0) collapsed
        cmd=[]
        for lab,fr,hl in demo:
            if hl and lab!="N" and (not cmd or cmd[-1]!=lab): cmd.append(lab)
        rows.append({"i":i,"kind":KIND.get(kind,hex(kind)),"keys":[s for s in slots[:12] if s],"jp":[s for s in slots[13:15] if s],
                     "demo_cmd":", ".join(cmd),"damage":r[0x151]})
    return rows
if __name__=='__main__':
    rows=load(sys.argv[1])
    json.dump(rows,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
    from collections import Counter
    print(Counter(r['kind'] for r in rows))
