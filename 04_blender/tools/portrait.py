"""Pictures of the built fighters on a transparent background: for the character select and for anything printed.

    blender -b --factory-startup -P 04_blender/tools/portrait.py                         the fighters in characters/portraits.json
    blender -b --factory-startup -P 04_blender/tools/portrait.py -- jobs.json            own list

A list has rows [project, clip, moment 0..1, file.png, turn in degrees, [materials to leave out], cut]. cut: "whole" (900 x 900), "portrait" (head and chest, 253 x 253)
or "portrait_large" (head and shoulders, 253 x 144: the engine's own sizes). Reads the projects, never changes them.
Results of the first form: 04_blender/renders/portraits/<project>/. 05_generate/tools/portraits.py puts them into the project at every build.
"""
import bpy,json,sys,os,math,struct; import numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J=os.path.join(os.environ.get("FE_DIR") or os.path.join(os.environ["LOCALAPPDATA"],"Programs","FightingEngine","0.1.0"),"Projects","")
def jobs():
    if "--" in sys.argv: return [r+["whole"]*(7-len(r)) for r in json.load(open(sys.argv[-1]))]
    out=[]
    for p,(clip,at,yaw) in json.load(open(os.path.join(HERE,"characters","portraits.json"),encoding="utf-8"))["fighters"].items():
        out+=[[p,clip,at,os.path.join(HERE,"04_blender","renders","portraits",p,cut+".png"),yaw,[],cut] for cut in("whole","portrait","portrait_large")]
    return out
def read(path):
    b=open(path,"rb").read(); n,k,_=struct.unpack_from("<3I",b,8); o,names=20,[]
    for _ in range(k): s,=struct.unpack_from("<I",b,o); names.append(b[o+4:o+4+s].decode()); o+=4+s
    return names,np.frombuffer(b,"<f4",n*k*16,o).reshape(n,k,4,4)
sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.samples=24; sc.cycles.transparent_max_bounces=32; sc.view_settings.view_transform="Standard"; sc.render.film_transparent=True
sc.render.resolution_x,sc.render.resolution_y=900,900; sc.world=bpy.data.worlds.new("w"); sc.world.use_nodes=True; sc.world.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); sc.world.node_tree.nodes["Background"].inputs[1].default_value=.75
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); cam.data.type="ORTHO"; cam.data.clip_start=.001
cache={}
for proj,clip,at,out,yaw,hide,cut in jobs():
    for o in list(bpy.data.objects):
        if o is not cam: bpy.data.objects.remove(o)
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera=cam; base=J+proj+"/"
    d=cache.get(proj) or cache.setdefault(proj,json.load(open(base+"fighter.json",encoding="utf-8")))
    V=d["vertices"]; I=d["indices"]; c=next(x for x in d["clips"] if x["name"]==clip); names,P=read(base+c["pose_file"]); f=round(at*(len(P)-1)); low=[x.lower() for x in names]
    jn=[d["nodes"][j]["name"].lower() for j in d["joints"]]; ib=np.array(d["inverse_bind"]).reshape(-1,4,4); M=np.array([ib[i]@(P[f][low.index(n)] if n in low else np.linalg.inv(ib[i])) for i,n in enumerate(jn)])
    pos=np.array([v["position"]+[1] for v in V]); q=np.zeros((len(V),3))
    for i,v in enumerate(V):
        for j,w in zip(v["joints"],v["weights"]): q[i]+=w*(pos[i]@M[j])[:3]
    a=math.radians(yaw); X=np.stack([q[:,0]*math.cos(a)+q[:,2]*math.sin(a),-(-q[:,0]*math.sin(a)+q[:,2]*math.cos(a)),q[:,1]],1); used=[]
    for p in d["parts"]:
        m=d["materials"][p["material"]]
        if any(h in m["name"] for h in hide): continue
        idx=I[p["start"]:p["start"]+p["count"]]; u,inv=np.unique(idx,return_inverse=True); used.append(X[u])
        me=bpy.data.meshes.new(m["name"]); me.from_pydata([tuple(x) for x in X[u]],[],[tuple(int(z) for z in inv[k:k+3]) for k in range(0,len(idx),3)]); uv=me.uv_layers.new()
        for l in me.loops: t=V[u[l.vertex_index]]["uv"]; uv.data[l.index].uv=(t[0],1-t[1])
        for z in me.polygons: z.use_smooth=proj!="Paul"
        mt=bpy.data.materials.new(m["name"]); mt.use_nodes=True; nt=mt.node_tree; nt.nodes.clear(); o_=nt.nodes.new("ShaderNodeOutputMaterial"); em=nt.nodes.new("ShaderNodeEmission"); df=nt.nodes.new("ShaderNodeBsdfDiffuse"); mix=nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value=.55
        for s in(em,df): s.inputs[0].default_value=m["base_color"]; nt.links.new(s.outputs[0],mix.inputs[1 if s is em else 2])
        last=mix.outputs[0]
        if m["texture"]:
            t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(base+m["texture"],check_existing=True); [nt.links.new(t.outputs[0],s.inputs[0]) for s in(em,df)]
            if m["alpha_mode"]!="OPAQUE":
                tr=nt.nodes.new("ShaderNodeBsdfTransparent"); mx=nt.nodes.new("ShaderNodeMixShader"); al=t.outputs[1]
                if m["alpha_mode"]=="MASK": g=nt.nodes.new("ShaderNodeMath"); g.operation="GREATER_THAN"; g.inputs[1].default_value=m["alpha_cutoff"]; nt.links.new(al,g.inputs[0]); al=g.outputs[0]
                nt.links.new(al,mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(last,mx.inputs[2]); last=mx.outputs[0]
        nt.links.new(last,o_.inputs[0]); me.materials.append(mt); sc.collection.objects.link(bpy.data.objects.new(m["name"],me))
    L=bpy.data.lights.new("s","SUN"); L.energy=2.5; lo=bpy.data.objects.new("s",L); lo.rotation_euler=(.9,.2,-.7); sc.collection.objects.link(lo)
    A=np.concatenate(used); lo_,hi=A.min(0),A.max(0); mid=(lo_+hi)/2; cam.data.ortho_scale=1.04*max(hi[0]-lo_[0],hi[2]-lo_[2]); cam.location=(mid[0],-20,mid[2]); cam.rotation_euler=(math.pi/2,0,0)
    sc.render.resolution_x,sc.render.resolution_y={"whole":(900,900),"portrait":(253,253),"portrait_large":(253,144)}[cut]
    if cut!="whole":
        h=P[f][low.index("head")][3]; hx=h[0]*math.cos(a)+h[2]*math.sin(a); wide=1.0 if cut=="portrait" else .85; high=wide*sc.render.resolution_y/253      # metres in the picture
        near=[x for x in A if abs(x[0]-hx)<.13]; cam.data.ortho_scale=wide; cam.location=(hx,-20,max(x[2] for x in near)+.05-high/2)
    sc.render.filepath=out; bpy.ops.render.render(write_still=True)
