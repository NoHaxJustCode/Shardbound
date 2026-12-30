"""One posed scene rendered to flat passes; compose.py draws each option from them."""
import bpy, math, sys, random
from mathutils import Matrix, Vector
T="/tmp/ten"; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
MAT=dict(bg=0,Face=1,Eyes=2,Body=3,Hair=4,Cloth=5,Gear=6,Spear=7,Sword=7,glow=8,pillar=9,floor=10)
def aov_mat(name, mid, tex=None, alpha=False, col=(.5,.5,.5), who=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear()
    o=n.nodes.new("ShaderNodeOutputMaterial"); e=n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value=(*col,1); last=e.outputs[0]
    if tex:
        t=n.nodes.new("ShaderNodeTexImage"); t.image=tex; n.links.new(t.outputs[0],e.inputs[0])
        if alpha:
            mx=n.nodes.new("ShaderNodeMixShader"); tr=n.nodes.new("ShaderNodeBsdfTransparent")
            n.links.new(t.outputs["Alpha"],mx.inputs[0]); n.links.new(tr.outputs[0],mx.inputs[1]); n.links.new(last,mx.inputs[2]); last=mx.outputs[0]
    n.links.new(last,o.inputs[0]); g=n.nodes.new("ShaderNodeNewGeometry")
    gt=None
    if alpha:   # outputs add up through transparency, so see-through texels must contribute nothing
        gt=n.nodes.new("ShaderNodeMath"); gt.operation="GREATER_THAN"; gt.inputs[1].default_value=.5; n.links.new(t.outputs["Alpha"],gt.inputs[0])
    for nm,val in (("mat",mid),("who",who)):
        a=n.nodes.new("ShaderNodeOutputAOV"); a.aov_name=nm; a.inputs["Value"].default_value=val
        if gt:
            x=n.nodes.new("ShaderNodeMath"); x.operation="MULTIPLY"; x.inputs[1].default_value=val; n.links.new(gt.outputs[0],x.inputs[0]); n.links.new(x.outputs[0],a.inputs["Value"])
    for nm,sk in (("pos","Position"),("nrm","Normal")):
        a=n.nodes.new("ShaderNodeOutputAOV"); a.aov_name=nm; src=g.outputs[sk]
        if gt:
            x=n.nodes.new("ShaderNodeVectorMath"); x.operation="SCALE"; n.links.new(src,x.inputs[0]); n.links.new(gt.outputs[0],x.inputs["Scale"]); src=x.outputs[0]
        n.links.new(src,a.inputs["Color"])
    return m
def fbx(p):
    b=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p); return [o for o in bpy.data.objects if o not in b]
def hero(W,clip,weapon,frame,at,yaw,who,morph):
    objs=fbx(f"{T}/{W}/SK_{W.title()}.fbx"); arm=next(o for o in objs if o.type=="ARMATURE")
    cl=next(o for o in fbx(f"{T}/{W}/{clip}.fbx") if o.type=="ARMATURE")
    for pb in arm.pose.bones:
        if pb.name in cl.pose.bones:
            c=pb.constraints.new("COPY_TRANSFORMS"); c.target,c.subtarget=cl,pb.name
    sc.frame_set(frame); bpy.context.view_layer.update()
    h=bpy.data.objects.new(W,None); sc.collection.objects.link(h)
    for o in (arm,cl):
        while o.parent: o=o.parent
        o.parent=h
    bpy.context.view_layer.update()
    wp=[o for o in fbx(f"{T}/{W}/{weapon}.fbx") if o.type=="MESH"]
    grip=arm.matrix_world@arm.pose.bones["weapon_r"].matrix
    for o in wp:
        sc_=o.matrix_world.to_scale().x; loc,q,_=grip.decompose()
        o.matrix_world=Matrix.Translation(loc)@q.to_matrix().to_4x4()@Matrix.Scale(sc_,4); o.parent=h
    done={}
    for o in [o for o in objs if o.type=="MESH"]+wp:
        for i,m in enumerate(o.data.materials):
            slot=m.name.split(".")[0][2:]; kind=slot.split("_")[-1]
            if slot not in done: done[slot]=aov_mat("h"+slot,MAT[kind],bpy.data.images.load(f"{T}/{W}/T_{slot}_D.png"),kind=="Eyes",who=who)
            o.data.materials[i]=done[slot]
        if o.type=="MESH" and o.data.shape_keys:
            for k,v in morph.items():
                if k in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[k].value=v
    h.location=at; h.rotation_euler.z=math.radians(yaw); bpy.context.view_layer.update()
    if W=="mira":   # lay the spear diagonally across the frame, turning about the grip
        bpy.context.view_layer.update()
        G=(h.matrix_world@grip).translation
        P=[o.matrix_world@v.co for o in wp for v in o.data.vertices]
        d=(max(P,key=lambda p:(p-G).length)-G).normalized()
        R=Matrix.Translation(G)@d.rotation_difference(Vector((-.15,.93,-.34)).normalized()).to_matrix().to_4x4()@Matrix.Translation(-G)
        for o in wp: o.matrix_world=R@o.matrix_world
        bpy.context.view_layer.update()
    # weapon tip and butt, for the glow
    pts=[o.matrix_world@v.co for o in wp for v in o.data.vertices]
    g=(h.matrix_world@grip).translation
    far=max(pts,key=lambda p:(p-g).length)
    if W=="mira": far=min(pts,key=lambda p:(p-g).dot(far-g))
    print("WEAPON",W,tuple(g),tuple(far))
    return g,far
F=int(sys.argv[-3]) if len(sys.argv)>3 else 12
a=hero("mira","A_Mira_Lance_Attack","SM_Mira_Spear",13,(.2,-.36,0),-28,1,{"ALL_Angry":.25})
b=hero("cael","A_Cael_Slash_Attack","SM_Cael_Sword",12,(-.55,.48,0),48,2,{"ALL_Serious":1.0})
def mesh(name,verts,faces,mid,col,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    me.materials.append(aov_mat(name,mid,col=col)); 
    for p in me.polygons: p.use_smooth=smooth
    return o
def tube(x,y,z0,z1,r,flutes=20,depth=.07,mid=9,col=(.5,.5,.5)):
    N=flutes*8; v=[]; f=[]
    for z in (z0,z1):
        for i in range(N):
            t=i/N*math.tau; rr=r*(1-depth*abs(math.sin(t*flutes/2)))
            v.append((x+rr*math.cos(t),y+rr*math.sin(t),z))
    for i in range(N): j=(i+1)%N; f.append((i,j,j+N,i+N))
    mesh("col",v,f,mid,col)
def box(x0,x1,y0,y1,z0,z1,mid,col):
    v=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    mesh("box",v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)],mid,col)
box(-30,12,-20,20,-.3,0,10,(.5,.5,.5))
for y in (-2.6,2.5,-6.2,6.1):
    for x in (-5.5,):
        tube(x,y,.9,9,.75); tube(x,y,.0,.35,1.05,mid=9,flutes=2,depth=0); tube(x,y,.35,.9,.9,flutes=40,depth=.04)
box(-9,-8.6,-14,-.9,0,12,9,(.3,.3,.3)); box(-9,-8.6,.9,14,0,12,9,(.3,.3,.3))
box(-12,-11.9,-1,1,0,9,8,(1,1,1))
box(-7,-4,-14,14,0,.18,9,(.4,.4,.4))
# a few fallen weapons on the floor, far back
random.seed(3)
for i in range(7):
    y=random.choice((-1,1))*random.uniform(1.6,4.5); x=random.uniform(-4,-2.2); t=random.uniform(0,math.pi)
    box(x-.02,x+.02,y-.7,y+.7,.01,.05,6,(.04,.03,.06))
cam=bpy.data.cameras.new("c"); cam.lens=43; cam.sensor_width=36; co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
pos=Vector((3.55,0,.92)); look=Vector((0,.02,1.2)); co.location=pos; co.rotation_euler=(look-pos).to_track_quat("-Z","Y").to_euler()
cam.dof.use_dof=False
sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.view_settings.view_transform="Standard"; sc.render.film_transparent=True
vl=sc.view_layers[0]; vl.use_pass_z=True
for nm,t in (("mat","VALUE"),("who","VALUE"),("pos","COLOR"),("nrm","COLOR")):
    x=vl.aovs.add(); x.name,x.type=nm,t
r,c=sc.render,sc.cycles
r.resolution_x,r.resolution_y,c.filter_width=3200,1800,.01; c.samples=1; c.use_adaptive_sampling=False; c.use_denoising=False
r.image_settings.media_type="MULTI_LAYER_IMAGE"; r.image_settings.file_format="OPEN_EXR_MULTILAYER"; r.image_settings.color_depth="32"
r.filepath=f"{T}/out/id.exr"; bpy.ops.render.render(write_still=True)
import json
from bpy_extras.object_utils import world_to_camera_view as w2c
def scr(p): q=w2c(sc,co,p); return [q.x*1600,(1-q.y)*900]
json.dump({"mira":[scr(a[0]),scr(a[1])],"cael":[scr(b[0]),scr(b[1])],"cam":list(pos)},open(f"{T}/out/pts.json","w"))
