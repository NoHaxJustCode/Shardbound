"""Small modelling kit: numpy meshes -> Blender. Written from scratch for the style tests."""
import bpy, numpy as np, math, time
from mathutils import Matrix, Vector
from scipy.spatial import ConvexHull
A=lambda *a: np.array(a,float)
def unit(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def T(x,y=0,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
def R(ax,deg):
    a=math.radians(deg); c,s=math.cos(a),math.sin(a); m=np.eye(4)
    i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[ax]; m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s; return m
def S(x,y=None,z=None):
    y=x if y is None else y; z=x if z is None else z; return np.diag([x,y,z,1.])
def xf(M,v): v=np.asarray(v,float); return v@M[:3,:3].T+M[:3,3]
def frame(o,x,z=(0,0,1)):
    """matrix whose +X points along x, +Z near z"""
    x=unit(x); y=unit(np.cross(z,x)); zz=np.cross(x,y); m=np.eye(4); m[:3,0]=x;m[:3,1]=y;m[:3,2]=zz;m[:3,3]=o; return m
def reset(eng='CYCLES'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- meshes: every generator returns (verts Nx3, faces list)
def join(*ms):
    V=[];F=[];o=0
    for v,f in ms: V.append(v);F+= [tuple(i+o for i in q) for q in f];o+=len(v)
    return np.concatenate(V),F
def tr(M,m): 
    v=xf(M,m[0]); f=m[1]
    if np.linalg.det(M[:3,:3])<0: f=[q[::-1] for q in f]
    return v,f
def catmull(P,n):
    P=np.asarray(P,float); 
    if P.ndim==1: P=P[:,None]
    m=len(P)-1; t=np.linspace(0,m,n); i=np.minimum(t.astype(int),m-1); f=(t-i)[:,None]
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); a,b,c,d=Q[i],Q[i+1],Q[i+2],Q[i+3]
    return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
def grid_faces(r,n,closed=True):
    F=[]
    for i in range(r-1):
        for j in range(n if closed else n-1):
            k=(j+1)%n; F.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    return F
def sweep(P,w,d=None,n=12,m=None,hint=(0,0,1),cap='round',power=2.,smooth=True):
    """tube along points; w,d = half width / half depth lists (depth along hint)."""
    P=np.asarray(P,float); m=m or max(len(P)*4,8)
    w=np.broadcast_to(np.asarray(w,float),(len(P),)) if np.ndim(w)==0 else np.asarray(w,float)
    d=w if d is None else (np.full(len(P),float(d)) if np.ndim(d)==0 else np.asarray(d,float))
    if smooth:
        C=catmull(P,m); W=np.interp(np.linspace(0,1,m),np.linspace(0,1,len(w)),w); D=np.interp(np.linspace(0,1,m),np.linspace(0,1,len(d)),d)
        k=len(w)
        if k>2: W=np.maximum(catmull(w,m)[:,0],0); D=np.maximum(catmull(d,m)[:,0],0)
    else: C,W,D=P,w,d; m=len(P)
    t=unit(np.gradient(C,axis=0)); H=np.broadcast_to(np.asarray(hint,float),C.shape)
    X=unit(np.cross(t,H)); Y=np.cross(X,t)
    if cap=='round':
        a=np.array([80,60,38,16])*math.pi/180
        r0=min(W[0],D[0]); r1=min(W[-1],D[-1])
        C=np.vstack([C[0]-t[0]*r0*np.sin(a)[:,None],C,C[-1]+t[-1]*r1*np.sin(a[::-1])[:,None]])
        W=np.r_[W[0]*np.cos(a),W,W[-1]*np.cos(a[::-1])]; D=np.r_[D[0]*np.cos(a),D,D[-1]*np.cos(a[::-1])]
        X=np.vstack([np.repeat(X[:1],4,0),X,np.repeat(X[-1:],4,0)]);Y=np.vstack([np.repeat(Y[:1],4,0),Y,np.repeat(Y[-1:],4,0)])
    th=np.linspace(0,2*math.pi,n,endpoint=False); c,s=np.cos(th),np.sin(th)
    c=np.sign(c)*abs(c)**(2/power); s=np.sign(s)*abs(s)**(2/power)
    V=(C[:,None]+X[:,None]*(W[:,None]*c)[...,None]+Y[:,None]*(D[:,None]*s)[...,None]).reshape(-1,3)
    r=len(C); F=[q[::-1] for q in grid_faces(r,n)]
    F.append(tuple(range(n))); F.append(tuple(range((r-1)*n,r*n))[::-1])
    return V,F
def sphere(rx=1,ry=None,rz=None,n=24,m=14,fn=None):
    ry=rx if ry is None else ry; rz=rx if rz is None else rz
    ph=np.linspace(0,math.pi,m+1)[1:-1]; th=np.linspace(0,2*math.pi,n,endpoint=False)
    V=np.array([(math.sin(p)*math.cos(t),math.sin(p)*math.sin(t),-math.cos(p)) for p in ph for t in th])
    V=np.vstack([V,[0,0,-1],[0,0,1]]); F=grid_faces(m-1,n); k=len(V)
    F+=[(k-2,(j+1)%n,j) for j in range(n)]+[(k-1,(m-2)*n+j,(m-2)*n+(j+1)%n) for j in range(n)]
    if fn is not None: V=fn(V)
    return V*[rx,ry,rz],F
def lathe(prof,n=24,cap=True):
    """prof: list of (radius,z)"""
    th=np.linspace(0,2*math.pi,n,endpoint=False)
    V=np.array([(r*math.cos(t),r*math.sin(t),z) for r,z in prof for t in th]); r=len(prof); F=grid_faces(r,n)
    if cap: F+=[tuple(range(n))[::-1],tuple(range((r-1)*n,r*n))]
    return V,F
def torus(R0,r,n=48,k=10,a0=0,a1=360):
    full=abs(a1-a0)>=360; th=np.radians(np.linspace(a0,a1,n,endpoint=not full))
    ph=np.linspace(0,2*math.pi,k,endpoint=False)
    V=np.array([((R0+r*math.cos(p))*math.cos(t),(R0+r*math.cos(p))*math.sin(t),r*math.sin(p)) for t in th for p in ph])
    F=[]
    for i in range(n if full else n-1):
        for j in range(k): a,b=i*k+j,i*k+(j+1)%k; c,d=((i+1)%n)*k+(j+1)%k,((i+1)%n)*k+j; F.append((a,d,c,b))
    if not full: F+=[tuple(range(k)),tuple(range((n-1)*k,n*k))[::-1]]
    return V,F
def box(x,y,z):
    x,y,z=x/2,y/2,z/2
    V=A((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z))
    return V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def prism(poly,z0,z1,inset=0):
    """extruded xy polygon (ccw)"""
    p=np.asarray(poly,float); n=len(p); 
    if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])<0: p=p[::-1]
    c=p.mean(0); q=c+(p-c)*(1-inset)
    V=np.vstack([np.c_[p,np.full(n,z0)],np.c_[q,np.full(n,z1)]])
    return V,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
def plate(poly,t,ridge=0.0,inset=.0):
    """blade / flat shape in XZ plane, thickness along Y, ridge = extra thickness along the centre polygon"""
    p=np.asarray(poly,float); n=len(p); c=p.mean(0)
    if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])<0: p=p[::-1]
    V=np.vstack([np.c_[p[:,0],np.full(n,-t),p[:,1]],np.c_[p[:,0],np.full(n,t),p[:,1]]])
    return V,[tuple(range(n)),tuple(range(n,2*n))[::-1]]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
def blade(st,edge=.004):
    """st: list of (x,halfwidth,halfthick); diamond section, width along Z"""
    V=[];F=[]
    for x,w,h in st: V+=[(x,0,w),(x,-h,0),(x,0,-w),(x,h,0)]
    F=[q for q in grid_faces(len(st),4)]; n=len(st); F+=[(3,2,1,0),(4*n-4,4*n-3,4*n-2,4*n-1)]
    return np.array(V,float),F
def hull(P):
    h=ConvexHull(P); P=np.asarray(P); idx={v:i for i,v in enumerate(h.vertices)}; c=P[h.vertices].mean(0)
    F=[]
    for s in h.simplices:
        a,b,d=P[s]; f=[idx[i] for i in s]
        if np.dot(np.cross(b-a,d-a),a-c)<0: f=f[::-1]
        F.append(tuple(f))
    return P[h.vertices],F
def rock(size,seed,n=26,p=3.2,jit=.12):
    """faceted boulder from points on a superellipsoid"""
    r=np.random.default_rng(seed); d=unit(r.normal(size=(n,3))); k=(abs(d)**p).sum(1)**(-1/p)
    return hull(d*k[:,None]*(1+r.uniform(-jit,jit,(n,1)))*np.asarray(size)/2)
def crystal(h,r,n=6,tip=.35,seed=0,base=.75):
    g=np.random.default_rng(seed); prof=[(r*base,0),(r,h*(1-tip)),(0.012*r,h)]
    v,f=lathe(prof,n); o=g.uniform(-.18,.18,2)*r; v[2*n:,:2]+=o; v[n:2*n,2]+=g.uniform(-.08,.08,n)*h; return v,f
def sheet(P,nu=None,nv=None):
    """P: (U,V,3) control grid -> smooth open sheet"""
    P=np.asarray(P,float); u,v,_=P.shape; nu=nu or u*4; nv=nv or v*4
    Q=np.stack([catmull(P[:,j],nu) for j in range(v)],1); Q=np.stack([catmull(Q[i],nv) for i in range(nu)],0)
    return Q.reshape(-1,3),grid_faces(nu,nv,False)
def ik(a,b,l1,l2,pole):
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; L=np.linalg.norm(d); u=d/L; L2=min(L,(l1+l2)*.999)
    x=(l1*l1-l2*l2+L2*L2)/(2*L2); h=math.sqrt(max(l1*l1-x*x,0)); p=np.asarray(pole,float); p=unit(p-u*np.dot(p,u))
    if L>L2: b=a+u*L2
    return a+u*x+p*h,b
def sdf_mesh(fn,lo,hi,res):
    from skimage.measure import marching_cubes
    lo,hi=np.asarray(lo,float),np.asarray(hi,float); n=np.ceil((hi-lo)/res).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*res for i in range(3)],indexing='ij'),-1).astype(np.float32)
    v,f,_,_=marching_cubes(fn(g),0,spacing=(res,)*3); return v+lo,[tuple(q[::-1]) for q in f.tolist()]
# ---------- blender side
def obj(m,mat,name='o',smooth=True,sub=0,bevel=0,seg=2,solid=0,angle=None,col=None,offset=0,coll=None):
    v,f=m; me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(),[],[tuple(int(i) for i in q) for q in f]); me.update()
    o=bpy.data.objects.new(name,me); (coll or bpy.context.scene.collection).objects.link(o)
    for q in (mat if isinstance(mat,(list,tuple)) else [mat]): me.materials.append(q)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if smooth and angle: 
        me.set_sharp_from_angle(angle=math.radians(angle))
    if solid: q=o.modifiers.new('s','SOLIDIFY');q.thickness=solid;q.offset=offset
    if bevel: q=o.modifiers.new('b','BEVEL');q.width=bevel;q.segments=seg;q.limit_method='ANGLE';q.angle_limit=math.radians(25)
    if sub: q=o.modifiers.new('u','SUBSURF');q.levels=sub;q.render_levels=sub
    if col is not None: setcol(me,col)
    return o
def setcol(me,col,name='Col'):
    a=me.color_attributes.new(name,'FLOAT_COLOR','POINT'); c=np.asarray(col,float)
    if c.ndim==1: c=np.tile(c,(len(me.vertices),1))
    if c.shape[1]==3: c=np.c_[c,np.ones(len(c))]
    a.data.foreach_set('color',c.astype(np.float32).ravel())
def lin(h):
    if isinstance(h,str): h=[int(h.lstrip('#')[i:i+2],16)/255 for i in (0,2,4)]
    h=np.asarray(h,float); return np.where(h<=.04045,h/12.92,((h+.055)/1.055)**2.4)
class Batch:
    """merge many pieces, with a colour per piece"""
    def __init__(s): s.m=[];s.c=[]
    def add(s,m,c): s.m.append(m); s.c.append(np.tile(np.r_[lin(c),1.] ,(len(m[0]),1)))
    def build(s,mat,**k): return obj(join(*s.m),mat,col=np.concatenate(s.c),**k)
class Cam:
    """camera on an arc, looking at ground point `look`; px() puts a pixel on the ground"""
    def __init__(s,elev=40,ortho=12.8,dist=30,lens=None,look=(0,0,0),shift=(0,0)):
        sc=bpy.context.scene; c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
        e=math.radians(elev); s.dir=A(0,math.cos(e),-math.sin(e)); s.up=A(0,math.sin(e),math.cos(e)); s.pos=A(*look)-s.dir*dist
        o.matrix_world=Matrix(((1,0,0,s.pos[0]),(0,s.up[1],-s.dir[1],s.pos[1]),(0,s.up[2],-s.dir[2],s.pos[2]),(0,0,0,1)))
        s.o=o;s.c=c;s.lens=lens;s.ortho=ortho
        if lens: c.lens=lens;c.sensor_width=36
        else: c.type='ORTHO';c.ortho_scale=ortho
        c.clip_end=200
    def px(s,x,y,z=0):
        a,b=(x-640)/1280,(360-y)/1280
        if s.lens: p=s.pos;d=s.dir+(a*A(1,0,0)+b*s.up)*36/s.lens
        else: p=s.pos+(a*A(1,0,0)+b*s.up)*s.ortho;d=s.dir
        return p+d*((z-p[2])/d[2])
    def to(s,P):
        q=np.asarray(P,float)-s.pos; x,y,z=q[...,0],q@s.up,q@s.dir
        k=(s.lens/36/z) if s.lens else 1/s.ortho
        return np.stack([640+1280*x*k,360-1280*y*k],-1)
def render(path,spp=32,scale=1,crop=None,threads=2,denoise=True,filt=1.5,bounces=4,view='Standard',exr=False,transparent=False,look='None',exposure=0):
    sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_denoising=denoise
    if denoise: c.denoiser='OPENIMAGEDENOISE'
    c.use_adaptive_sampling=denoise; c.adaptive_threshold=.03
    c.max_bounces=bounces;c.diffuse_bounces=min(bounces,3);c.glossy_bounces=min(bounces,2);c.transmission_bounces=bounces;c.transparent_max_bounces=16
    c.caustics_reflective=False;c.caustics_refractive=False; c.pixel_filter_type='BLACKMAN_HARRIS' if filt>1 else 'BOX'; c.filter_width=filt
    c.sample_clamp_indirect=4
    r.threads_mode='FIXED';r.threads=threads;r.resolution_x=int(1280*scale);r.resolution_y=int(720*scale);r.resolution_percentage=100
    r.use_border=bool(crop);r.use_crop_to_border=bool(crop); r.film_transparent=transparent
    if crop: r.border_min_x,r.border_max_x=crop[0]/1280,crop[2]/1280;r.border_min_y,r.border_max_y=1-crop[3]/720,1-crop[1]/720
    sc.view_settings.view_transform=view;sc.view_settings.look=look;sc.view_settings.exposure=exposure; sc.display_settings.display_device='sRGB'
    i=r.image_settings; i.file_format='OPEN_EXR' if exr else 'PNG'
    i.color_mode='RGBA' if transparent else 'RGB'; i.color_depth='32' if exr else '16'
    r.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',path,round(time.time()-t,1),'s',flush=True)
def sun(d,power=3,angle=2,color=(1,1,1)):
    l=bpy.data.lights.new('sun','SUN');l.energy=power;l.angle=math.radians(angle);l.color=color;o=bpy.data.objects.new('sun',l);bpy.context.scene.collection.objects.link(o)
    o.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler();return o   # d = direction TO the light
def area(p,target,size,power,color=(1,1,1)):
    l=bpy.data.lights.new('a','AREA');l.energy=power;l.size=size;l.color=color;o=bpy.data.objects.new('a',l);bpy.context.scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(Vector(p)-Vector(target)).to_track_quat('Z','Y').to_euler();return o
def world(c,s=1):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;b=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]
    b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=s
# ---------- face decals drawn with supersampled polygons; coordinates -1..1 in (y right on image, z up)
import cv2
class Paint:
    def __init__(s,n=1024,bg=(1,1,1)): s.n=n; s.im=np.ones((n,n,3))*np.asarray(bg,float)
    def _m(s,P,blur=0):
        m=np.zeros((s.n*2,s.n*2),np.uint8); q=np.asarray(P,float); q=np.c_[(q[:,0]+1)*s.n,(1-q[:,1])*s.n]
        cv2.fillPoly(m,[np.round(q*16).astype(np.int32)],255,cv2.LINE_AA,4); m=cv2.resize(m,(s.n,s.n),interpolation=cv2.INTER_AREA)/255.
        return cv2.GaussianBlur(m,(0,0),blur*s.n) if blur else m
    def poly(s,P,c,a=1,blur=0,clip=None):
        m=s._m(P,blur)*a
        if clip is not None: m=m*s._m(clip)
        s.im+= (np.asarray(c,float)-s.im)*m[...,None]
    def curve(s,P,w,c,a=1,clip=None,n=40):
        C=catmull(P,n); W=catmull(w,n)[:,0]*.5; t=unit(np.gradient(C,axis=0)); N=np.c_[-t[:,1],t[:,0]]
        s.poly(np.vstack([C+N*W[:,None],(C-N*W[:,None])[::-1]]),c,a,clip=clip)
    def image(s,name):
        im=bpy.data.images.new(name,s.n,s.n); a=np.ones((s.n,s.n,4),np.float32); a[...,:3]=np.clip(s.im,0,1)[::-1]; im.pixels.foreach_set(a.ravel()); im.pack(); return im
def ell(cx,cy,rx,ry,n=48,rot=0):
    t=np.linspace(0,2*math.pi,n,endpoint=False); x,y=rx*np.cos(t),ry*np.sin(t); a=math.radians(rot)
    return np.c_[cx+x*math.cos(a)-y*math.sin(a),cy+x*math.sin(a)+y*math.cos(a)]
def planar_uv(o,V,box):
    """uv from (y,z) of local verts V; box=(ymin,ymax,zmin,zmax). image right = character's right seen from front => -y"""
    uv=o.data.uv_layers.new(name='UV'); y0,y1,z0,z1=box
    li=np.empty(len(o.data.loops),int); o.data.loops.foreach_get('vertex_index',li); p=V[li]
    u=(p[:,1]-y0)/(y1-y0); v=(p[:,2]-z0)/(z1-z0); uv.data.foreach_set('uv',np.c_[u,v].astype(np.float32).ravel())
