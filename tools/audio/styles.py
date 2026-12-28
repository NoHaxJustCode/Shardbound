import sys,os; sys.path.insert(0,'/home/user/Shardbound/tools/audio')
from foley import layer as L, build, RATE
import numpy as np
# k = take number 0..2
def P(b,k): return f"{b}_{k:03d}"
def lance(st,k):
    if st=='A': return build([L(P('impactMetal_light',k),-5,speed=.86),L(P('impactMining',k),0,speed=1.25,low=150,hold=.09),L(P('impactPunch_medium',k),-5,at=0,peak=False,speed=1.35,hold=.1),L('knifeSlice',-17,at=.0,peak=True,speed=1.1,hold=.2)],-14)
    if st=='B': return build([L(P('impactMetal_medium',k),-3,speed=.8),L(P('impactMining',k),0,speed=.9,hold=.16),L(P('impactPlate_heavy',k),-5,speed=.9),L(P('impactSoft_medium',k),-4,speed=.8),L(P('impactGeneric_light',k),-9,at=.05,speed=1.2,low=500)],-12.5,1.4,.12)
    return build([L(P('impactMetal_light',k),-3,speed=1.18),L(P('impactGlass_light',k),-9,at=.004,speed=1.25),L('drawKnife2',-12,at=.02,peak=True,speed=1.25,hold=.2),L(P('impactPunch_medium',k),-6,speed=1.6,hold=.07),L(P('impactGlass_medium',k),-14,at=.03,speed=1.7,low=900)],-14,1,.16)
def sword(st,k):
    if st=='A': return build([L('knifeSlice2',-9,at=.012,peak=True,speed=.82,hold=.25),L(P('impactPlate_medium',k),-3,speed=1.0,low=120),L(P('impactMining',k),-2,speed=1.05,low=120,hold=.12),L(P('impactPunch_heavy',k),-5,speed=1.2,hold=.12)],-13.5)
    if st=='B': return build([L('knifeSlice',-10,at=.012,peak=True,speed=.62,hold=.3),L(P('impactPlate_heavy',k),-1,speed=.78),L(P('impactMining',k),0,speed=.75,hold=.22),L(P('impactPunch_heavy',k),-3,speed=.9,hold=.18),L(P('impactMetal_medium',k),-5,speed=.6)],-12,1.5,.11)
    return build([L('knifeSlice2',-6,at=.012,peak=True,speed=1.0,hold=.25),L('drawKnife1',-11,at=.04,peak=True,speed=.85,hold=.22),L(P('impactMetal_medium',k),-4,speed=1.0),L(P('impactPlate_light',k),-7,speed=1.15,low=200),L(P('impactPunch_heavy',k),-6,speed=1.5,hold=.08)],-13.5,1.1,.16)
def rubble(k,at,n,g,sp,rng):
    names=['impactMining','impactGeneric_light','footstep_concrete']
    return [L(P(names[i%3],int(rng.integers(0,5))),g-1.4*i+rng.normal(0,1.5),at=at+i*.055+rng.uniform(0,.04),speed=sp*rng.uniform(.8,1.25),low=250,hold=.12) for i in range(n)]
def slam(st,k):
    r=np.random.default_rng(5+k)
    if st=='A': return build([L(P('impactMining',k),0,speed=.62),L(P('impactSoft_heavy',k),-3,speed=.8),L(P('impactMining',k+1),-4,at=.02,speed=.9,low=200),*rubble(k,.07,6,-9,1,r)],-10.5,1.3,.16)
    if st=='B': return build([L(P('impactMining',k),0,speed=.45),L(P('impactSoft_heavy',k),0,speed=.6),L(P('impactPlate_heavy',k),-7,speed=.45),L(P('impactMining',k+1),-3,at=.025,speed=.7,low=180),*rubble(k,.09,10,-6,.8,r)],-9.5,1.9,.16)
    return build([L(P('impactMining',k),0,speed=.7),L(P('impactPunch_heavy',k),-2,speed=.7),L(P('impactGlass_heavy',k),-8,speed=.8,low=250),*rubble(k,.05,5,-8,1.35,r),L(P('impactGlass_medium',k),-15,at=.06,speed=1.2,low=700)],-10.5,1.4,.18)
def dodge(st,k):
    c=['cloth4','cloth2','cloth4'][k]
    if st=='A': return build([L(c,0,at=.05,peak=True,speed=1.25,low=250,hold=.16),L('handleSmallLeather',-9,at=.02,speed=1.2,low=200,hold=.2),L(P('footstep_concrete',k),-5,at=.17,speed=1.0)],-18,1,.08)
    if st=='B': return build([L('cloth3',-2,at=.07,peak=True,speed=1.0,low=150,hold=.22),L('knifeSlice',-9,at=.08,peak=True,speed=.42,high=2600,hold=.35),L('beltHandle1',-13,at=.02,speed=1.1,low=300,hold=.2),L(P('footstep_concrete',k),-1,at=.2,speed=.8)],-17,1.1,.12)
    return build([L('knifeSlice2',-2,at=.08,peak=True,speed=.7,low=500,high=6500,hold=.3),L(c,-3,at=.06,peak=True,speed=1.5,low=350,hold=.14),L(P('footstep_concrete',k),-10,at=.18,speed=1.3)],-18,1,.1)
def hurt(st,k):
    if st=='A': return build([L(P('impactPunch_heavy',k),0,speed=1.1),L('dropLeather',-2,at=.02,peak=True,speed=1.1,hold=.2),L(P('impactPlate_light',k),-5,speed=1.0,low=300)],-13,1.2,.08)
    if st=='B': return build([L(P('impactPunch_heavy',k),0,speed=.82),L(P('impactSoft_heavy',k),-4,speed=.9),L(P('impactPlate_medium',k),-3,speed=.9,low=200),L('beltHandle2',-14,at=.05,speed=.9,hold=.25)],-12,1.7,.09)
    return build([L(P('impactPunch_medium',k),0,speed=1.15),L(P('impactPunch_heavy',k),-3,speed=1.3),L(P('impactGlass_light',k),-13,at=.005,speed=.7),L('cloth2',-9,at=.05,peak=True,speed=1.4,hold=.15)],-13,1.3,.12)
F=dict(lance_hit=lance,sword_hit=sword,slam=slam,dodge=dodge,hero_hurt=hurt)
if __name__=='__main__':
    sys.path.insert(0,'/home/user/Shardbound/tools/audio'); import make_audio as m
    for st in 'ABC':
        d=f'/tmp/styles/{st}'; os.makedirs(d,exist_ok=True); from pathlib import Path
        for n,f in F.items():
            for k in range(3):
                x=f(st,k); m.write_wav(Path(f'{d}/{n}_{k}.wav'),x)
            P_=np.abs(np.fft.rfft(x))**2;fr=np.fft.rfftfreq(len(x),1/RATE)
            e=np.sqrt(np.convolve(x**2,np.ones(441)/441,'same'));pk=int(e.argmax());dec=np.nonzero(e>e.max()*.1)[0][-1]-pk
            b=[int(100*P_[(fr>=a)&(fr<c)].sum()/P_.sum()) for a,c in((0,150),(150,600),(600,2500),(2500,8000),(8000,22050))]
            print(st,n.ljust(10),f"{len(x)/RATE:.2f}s peak@{pk/44.1:.0f}ms -20dB {dec/44.1:.0f}ms bands{b} max {np.abs(x).max():.2f}")
