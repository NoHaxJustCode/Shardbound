import OpenEXR,numpy as np,cv2,sys
def load(p):
    f=OpenEXR.File(p,separate_channels=True); ch={}
    for part in f.parts:
        for k,v in part.channels.items(): ch[".".join(k.split(".")[-2:])]=v.pixels
    return ch
tiles=[]
for n in sys.argv[1:]:
    c=load(f"/tmp/tw/out/{n}_id.exr"); s=load(f"/tmp/tw/out/{n}_sh.exr")
    a=np.dstack([c["Combined."+x] for x in "RGB"]).clip(0,1); a=a**(1/2.2)
    a=cv2.resize(a.astype(np.float32),(800,450),interpolation=cv2.INTER_AREA)
    l=cv2.resize(sum(s["Combined."+x] for x in "RGB").astype(np.float32)/3,(800,450))
    a*=np.clip(.45+.7*l,0,1.1)[...,None]
    al=cv2.resize(c["Combined.A"].astype(np.float32),(800,450))[...,None]
    a=a*al+np.float32([.55,.65,.75])*(1-al)
    t=(a.clip(0,1)*255).astype(np.uint8)[...,::-1].copy(); cv2.putText(t,n,(10,30),0,1,(0,0,0),2); tiles.append(t)
while len(tiles)%2: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite("/tmp/tw/out/quick.jpg",np.vstack([np.hstack(tiles[i:i+2]) for i in range(0,len(tiles),2)]))
