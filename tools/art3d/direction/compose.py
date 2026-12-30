import OpenEXR,numpy as np,cv2,json,sys
T="/tmp/ten/out"
f=OpenEXR.File(f"{T}/id.exr",separate_channels=True); ch={}
for p in f.parts:
    for k,v in p.channels.items(): ch[".".join(k.split(".")[-2:])]=v.pixels
H,W=ch["mat.X"].shape
def vec(n,c): return np.dstack([ch[f"{n}.{x}"] for x in c]).astype(np.float32)
alb=vec("Combined","RGB").clip(0,1); alb=np.where(alb<=.0031308,alb*12.92,1.055*alb**(1/2.4)-.055).astype(np.float32)
A=ch["Combined.A"]>.5; mat=np.rint(ch["mat.X"]).astype(np.uint8); mat[mat>10]=0; who=np.rint(ch["who.X"]).astype(np.uint8); who[who>2]=1
pos=vec("pos","RGB"); N=vec("nrm","RGB"); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-6
pts=json.load(open(f"{T}/pts.json")); cam=np.float32(pts["cam"]); V=cam-pos; V/=np.linalg.norm(V,axis=2,keepdims=True)+1e-6
N=np.where((N*V).sum(2,keepdims=True)<0,-N,N)
dep=np.where(A,ch["Depth.Z"],60).astype(np.float32)
hero=(who>0)&A; bg=~hero
def c(h): return np.float32([int(h[i:i+2],16) for i in (0,2,4)])/255
def norm(v): v=np.float32(v); return v/np.linalg.norm(v)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): return a+(b-a)*t[...,None]
def blur(a,s):
    if s<=0: return a
    if s>6:
        k=max(2,int(s/3)); small=cv2.resize(a,(W//k,H//k),interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(small,(0,0),s/k),(W,H))
    return cv2.GaussianBlur(a,(0,0),s)
def noise(seed,s):
    r=np.random.RandomState(seed).rand(int(H/s)+2,int(W/s)+2).astype(np.float32); return cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC)
def shift(a,dx,dy): return cv2.warpAffine(a,np.float32([[1,0,dx],[0,1,dy]]),(W,H),flags=cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE)
def diff(a,t):
    d=np.maximum(np.abs(a-np.roll(a,1,0)),np.abs(a-np.roll(a,1,1))); return (d.reshape(H,W,-1).max(2))>t
def glow_dots(layer,P,col,rng,rad):
    for (x,y),r in zip(P,rad):
        p=(int(x*2),int(y*2))
        if not(-20<p[0]<W+20 and -20<p[1]<H+20): continue
        cv2.circle(layer,p,max(1,int(r)),[float(v) for v in col*rng.uniform(.5,1.3)],-1,cv2.LINE_AA)
        if r>4.5:
            L=int(r*4)
            cv2.line(layer,(p[0]-L,p[1]),(p[0]+L,p[1]),[float(v) for v in col*.8],1,cv2.LINE_AA)
            cv2.line(layer,(p[0],p[1]-L),(p[0],p[1]+L),[float(v) for v in col*.8],1,cv2.LINE_AA)

def draw(o):
    L=norm(o["key"]); ndl=(N*L).sum(2)
    img=alb.copy()
    # ---- heroes: tones
    edge=np.select([mat==1,mat==3,mat==4,mat==5],[-.12,.05,.02,-.06],.1).astype(np.float32)
    w=o["soft"]; lit=smooth(edge-w,edge+w+1e-4,ndl)
    skin=(mat==1)|(mat==3)
    tint=np.where(skin[...,None],c(o["skin_shade"]),c(o["shade"]))
    toned=np.where(skin[...,None],np.minimum(img,tint),img*tint)
    if w>.15: toned=np.where(skin[...,None],mix(img,img*np.float32([.85,.72,.72]),np.ones((H,W),np.float32)),img*tint)
    h=mix(toned,img*c(o["lit"])*o["gain"],lit)
    if o.get("deep"):   # second, darker tone
        d=1-smooth(edge-.55-w,edge-.55+w+1e-4,ndl); h*=1-(d*np.where(skin,.08,.22))[...,None]
    h[mat==2]=img[mat==2]*o.get("eye",1.05)
    z=pos[...,2]
    if o.get("grad"):   # light falls off down the body, in the colour of the room
        g=smooth(1.75,.2,z)*o["grad"]; g[mat<=2]*=.15; h=mix(h,h*c(o["grad_col"]),g)
    half=norm(L+np.float32([1,0,.2])); nh=np.clip((N*(V+L)/np.linalg.norm(V+L,axis=2,keepdims=True)).sum(2),0,1)
    if o.get("spec"):
        metal=(mat==6)|(mat==7); gold=metal|((alb[...,0]>.55)&(alb[...,2]<.45)&(mat==5))
        band=smooth(.955,.975,nh)*gold*.7; h=h+(band*o["spec"])[...,None]*np.float32([1,.95,.82])
        band2=smooth(.55,.9,(N*V).sum(2))*metal*(.5+.5*np.sin((pos[...,2]+pos[...,1]*.6)*55)); h=h+(np.clip(band2-.5,0,1)*o["spec"])[...,None]*.3
    if o.get("halo"):   # the bright ring across anime hair
        nz=N[...,2]; ring=smooth(.22,.30,nz)*(1-smooth(.46,.54,nz))*(mat==4)*(noise(7,26)*.5+.6)
        h=h+(ring*o["halo"])[...,None]*(img*.8+.18)
    if o.get("blush"):
        face=(mat==1); h=mix(h,h*np.float32([1.04,.9,.9]),face*smooth(.35,.75,noise(2,90))*o["blush"])
    if o.get("trim"):   # gold piping set in from the edge of each cloth piece
        cloth=((mat==5)&hero).astype(np.uint8)
        dist=cv2.distanceTransform(cloth,cv2.DIST_L2,3)
        upper=smooth(.55,.75,z); hem=smooth(4,5,dist)*(1-smooth(9,10,dist))
        u=(pos[...,0]+pos[...,1])*95; v=(dist-20)/8
        motif=((np.abs(v)+np.abs((u%2)-1))<.85).astype(np.float32)
        line=np.maximum(hem,motif*(dist<30))*upper; line2=line*0
        gold=c("e9c36a")*(.55+.6*lit)[...,None]
        h=mix(h,gold,np.clip(line+line2*.8,0,1)*o["trim"])
    if o.get("paint"):  # brushy variation in the tones
        h*=1+((noise(3,22)-.5)*o["paint"]+(noise(4,6)-.5)*o["paint"]*.5)[...,None]*(mat!=2)[...,None]*(mat!=1)[...,None]
    img=np.where(hero[...,None],h,img)
    # ---- hall
    lam=np.clip((N*norm([.7,-.35,.6])).sum(2),0,1)
    up=smooth(0,6,z)
    base=mix(np.broadcast_to(c(o["bg_low"]),(H,W,3)),np.broadcast_to(c(o["bg_high"]),(H,W,3)),up)
    hall=base*(.62+.6*lam)[...,None]
    floor=(mat==10)
    hall=np.where(floor[...,None],c(o["floor"])*(.8+.4*smooth(-7,1,pos[...,0]))[...,None],hall)
    # soft light from the doorway on the stone and floor
    door=np.exp(-((pos[...,1]/1.8)**2))*smooth(3,-9,pos[...,0])
    hall=hall+(door*.45)[...,None]*c(o["door"])
    sh=np.zeros((H,W),np.float32)
    for x,y in ((.2,-.36),(-.55,.48)): sh=np.maximum(sh,np.exp(-(((pos[...,0]-x)/.45)**2+((pos[...,1]-y)/.45)**2))*floor)
    hall*=(1-.55*sh)[...,None]
    hall[mat==6]=c(o["bg_low"])*.35
    hall[mat==8]=c(o["door"])*.35+.72
    hall[~A]=c(o["bg_high"])*.6
    img=np.where(bg[...,None],hall,img).astype(np.float32)
    soft_bg=blur(img*bg[...,None],o["dof"]); wt=blur(bg.astype(np.float32),o["dof"])
    img=np.where(bg[...,None],soft_bg/np.maximum(wt,1e-4)[...,None],img)
    # ---- rim light: where a step towards the light leaves the figure
    for col,dx,dy,k in o["rim"]:
        px=o["rimw"]; d2=shift(dep,-dx*px,-dy*px); w2=shift(who.astype(np.float32),-dx*px,-dy*px)
        r=((d2-dep>.12)|(np.abs(w2-who)>.5)&(d2>dep-.02))&hero&(mat!=2)
        r=blur(r.astype(np.float32),o.get("rimsoft",1.2))*hero
        r[mat==1]*=.45
        img=img+(r*k)[...,None]*c(col)*(1-img*.35)
    if o.get("wrap"):   # coloured light bleeding round the far side
        fr=smooth(.55,.05,(N*V).sum(2))*hero*(mat>2); img=img+(fr*smooth(-.2,.6,-N[...,1])*o["wrap"])[...,None]*c(o["rim"][0][0])
    # ---- lines
    if o["line"]>0:
        lap=np.abs(cv2.Laplacian((1/dep).astype(np.float32),cv2.CV_32F))
        sil=((lap>.012)|diff(who.astype(np.float32),.5))
        inner=(diff(mat.astype(np.float32),.5)|diff(alb,.22)&((mat==5)|(mat==6))|diff(N,.75))&hero&(mat!=2)&(mat!=1)
        sil&=~(cv2.dilate((mat<=2).astype(np.uint8)&hero.astype(np.uint8),np.ones((5,5))).astype(bool)&~diff(who.astype(np.float32),.5))
        heavy=cv2.dilate((sil&cv2.dilate(hero.astype(np.uint8),np.ones((5,5))).astype(bool)).astype(np.uint8),np.ones((3,3)),iterations=max(1,int(o["line"])))
        thin=inner.astype(np.uint8)
        if o["line"]>=1.5: thin=cv2.dilate(thin,np.ones((2,2)))
        e=np.clip(cv2.GaussianBlur((np.maximum(heavy,thin*(.75 if o["line"]>=1 else .5))).astype(np.float32),(0,0),.8)*1.2,0,1)*min(1,o["line"]+.25)
        lc=img*.28 if o.get("colline") else np.broadcast_to(c("17101f"),img.shape)
        img=mix(img,lc,e)
    # ---- glowing blades and sparks
    rng=np.random.RandomState(12); fx=np.zeros((H,W,3),np.float32); front=np.zeros((H,W,3),np.float32)
    for name,start,key in (("mira",.78,"glow"),("cael",.14,"glow2")):
        g,t=np.float32(pts[name][0]),np.float32(pts[name][1]); col=c(o[key])
        a=g+(t-g)*start
        if o["blade"]>0:
            core=np.zeros((H,W),np.float32)
            cv2.line(core,tuple(int(v) for v in a*2),tuple(int(v) for v in t*2),1.0,7,cv2.LINE_AA)
            occ=(~(hero&(dep<np.linalg.norm(cam-np.float32([0,0,1]))-.15))).astype(np.float32)
            core*=occ
            fx+=(blur(core,5)*.9+blur(core,22)*2.2+blur(core,70)*3.5)[...,None]*col*o["blade"]+(blur(core,1.5)*.8*o["blade"])[...,None]
        n=o["sparks"]
        if n:
            s=rng.beta(1.4,1.4,n); P=a[None]+(t-a)[None]*s[:,None]+rng.normal(0,55,(n,2))
            glow_dots(fx,P,col*.6+.4,rng,rng.gamma(1.3,2.2,n))
            centre=(g+np.float32([0,-60]))
            P=centre+rng.normal(0,1,(n,2))*np.float32([120,190])
            glow_dots(fx,P,col*.7+.3,rng,rng.gamma(1.2,1.8,n))
            glow_dots(front,centre+rng.normal(0,1,(n//8,2))*np.float32([220,260]),col*.6+.4,rng,rng.gamma(1.5,2.5,n//8))
    if o["sparks"]:
        behind=1-.82*hero.astype(np.float32)
        fx=fx*behind[...,None]+front
        fx+=blur(fx,9)*.9
    img=img+fx*(1-img*.4)
    # ---- bloom and grade
    br=np.clip(img-o.get("thresh",.78),0,None)
    img=img+(blur(br,14)*.7+blur(br,60)*.9)*o["bloom"]
    img=img.clip(0,1.4); img=np.where(img>.85,.85+.15*np.tanh((img-.85)/.15),img)
    lum=(img@np.float32([.25,.65,.1]))[...,None]
    img=lum+(img-lum)*o["sat"]; img=(img-.5)*o["con"]+.5
    img=img*mix(np.broadcast_to(c(o["shadow_grade"])*2,(H,W,3)),np.full((H,W,3),1,np.float32),smooth(0,.6,lum[...,0]))
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); vg=((xx/W-.5)**2*1.3+(yy/H-.5)**2)
    img*=(1-o["vig"]*smooth(.12,.55,vg))[...,None]
    return cv2.resize((img.clip(0,1)*255).astype(np.uint8),(1600,900),interpolation=cv2.INTER_AREA)[...,::-1]

base=dict(key=[.75,-.55,.6],soft=.04,skin_shade="d99f98",shade="9288bc",lit="ffffff",gain=1.0,
    bg_low="5b4a86",bg_high="2e2657",floor="6a5890",door="c9ccff",dof=7,rim=[("5cc8ff",1,-.5,.95)],rimw=13,line=.8,colline=True,
    glow="49b8ff",glow2="ffa63d",blade=1.0,sparks=170,bloom=.9,sat=1.08,con=1.04,shadow_grade="7f7b86",vig=.35,halo=.35,spec=.5,grad=.45,grad_col="8c8fe0")
def V_(**k): return {**base,**k}
OPTIONS=[
 ("Closest to your picture",V_(glow2="6fd0ff",wrap=.25,deep=False)),
 ("Crisp TV anime",V_(soft=.004,line=1.8,colline=False,spec=.0,halo=.55,grad=0,rim=[("cfe9ff",1,-.6,.8)],rimw=9,rimsoft=.6,dof=0,sparks=60,bloom=.45,sat=1.12,vig=.15)),
 ("Soft painted",V_(soft=.45,line=0,lit="fff6ee",shade="a79ad0",grad=.55,rim=[("b9d4ff",1,-.6,.55),("ffb7d9",-1,-.2,.3)],rimw=18,rimsoft=5,paint=.16,blush=.5,dof=16,sparks=90,bloom=1.25,halo=.25,spec=.25,con=.97)),
 ("Rich costume detail",V_(soft=.08,deep=True,trim=1.0,spec=.95,halo=.6,line=.9,paint=.06,sparks=120)),
 ("Golden hour",V_(key=[.55,-.75,.55],bg_low="b77b55",bg_high="5a3550",floor="a8735f",door="ffe2ae",rim=[("ffc46a",1,-.5,1.05),("7fa8ff",-1,0,.45)],lit="fff0dc",shade="9a84ad",glow="ffcf5a",glow2="ff8a3d",grad=.35,grad_col="d99a80",shadow_grade="857a7a",sparks=130)),
 ("Bright day",V_(bg_low="e8dcc8",bg_high="8fb6e0",floor="cdbfae",door="ffffff",rim=[("ffffff",1,-.6,.55)],shade="a9a6cf",glow="7fd8ff",glow2="ffb84d",grad=0,blade=.55,sparks=45,bloom=.45,sat=1.1,vig=.1,shadow_grade="808084",dof=5,gain=1.02,wrap=0)),
 ("Night duel",V_(key=[.4,-.9,.35],lit="c9d2f5",gain=.98,shade="5a5690",skin_shade="b88289",bg_low="22264f",bg_high="0b0c22",floor="1c2145",door="6f8cff",rim=[("4fe0ff",1,-.5,1.25),("ff4f8b",-1,-.15,1.0)],rimw=15,glow="3fd8ff",glow2="ff4f7a",grad=.6,grad_col="6a70d0",bloom=1.2,vig=.55,con=1.1,eye=1.15)),
 ("Bold ink and colour",V_(soft=.003,deep=True,line=2.6,colline=False,shade="7a6aa8",bg_low="7d2440",bg_high="2a0f24",floor="5c1c36",door="ffd9c2",rim=[("ff5a5a",-1,-.2,.9),("ffffff",1,-.6,.6)],rimw=10,rimsoft=.5,glow="fff0d0",glow2="ff5030",sparks=40,blade=.7,dof=0,spec=0,halo=.5,grad=0,sat=1.18,con=1.12,bloom=.35)),
 ("Crystal teal",V_(bg_low="1f6f74",bg_high="0f2f45",floor="23646a",door="c8fff0",rim=[("4dffd0",1,-.5,1.0)],shade="7f97b5",glow="4dffc8",glow2="ffc24d",grad_col="78c8c0",wrap=.3,soft=.12,sparks=240,paint=.05)),
 ("Film look",V_(soft=.2,line=.35,lit="fff2e6",shade="8a80a8",deep=True,key=[.6,-.8,.5],bg_low="4a4a66",bg_high="1a1b2c",floor="3c3b52",door="e8ecff",dof=26,rim=[("bcd6ff",1,-.5,.8)],rimw=16,rimsoft=3,sparks=70,bloom=1.0,sat=.9,con=1.1,vig=.5,spec=.7,halo=.3,paint=.08,trim=.55)),
]
want=[int(a) for a in sys.argv[1:]] or range(1,11)
for i in want:
    name,o=OPTIONS[i-1]; out=draw(o).copy()
    cv2.rectangle(out,(24,24),(24+92,24+92),(20,14,22),-1)
    s=str(i); (tw,th),_=cv2.getTextSize(s,cv2.FONT_HERSHEY_DUPLEX,2.2,4)
    cv2.putText(out,s,(70-tw//2,70+th//2),cv2.FONT_HERSHEY_DUPLEX,2.2,(255,255,255),4,cv2.LINE_AA)
    cv2.putText(out,name,(136,82),cv2.FONT_HERSHEY_DUPLEX,1.1,(20,14,22),7,cv2.LINE_AA)
    cv2.putText(out,name,(136,82),cv2.FONT_HERSHEY_DUPLEX,1.1,(255,255,255),2,cv2.LINE_AA)
    cv2.imwrite(f"{T}/{i:02d}.png",out); print(i,name,flush=True)
