import numpy as np, json
from PIL import Image
D="/tmp/cafework/1x/"; O="/tmp/cafework/layers/"
import os; os.makedirs(O, exist_ok=True)
def bands(v):
    idx=np.nonzero(v)[0]; out=[]; s=p=idx[0]
    for r in idx[1:]:
        if r!=p+1: out.append((s,p)); s=r
        p=r
    out.append((s,p)); return out
pieces=[]
def emit(name, a, x0,x1,y0,y1):
    m=np.zeros_like(a); m[y0:y1+1,x0:x1+1]=a[y0:y1+1,x0:x1+1]
    Image.fromarray(m).save(O+name+".png"); pieces.append(dict(name=name, box=[int(x0),int(y0),int(x1),int(y1)], base_y=int(y1)+1))
for f in ["booths","tables"]:
    a=np.array(Image.open(D+f+".png")); al=a[...,3]>0
    k=0
    for c0,c1 in bands(al.any(0)):
        for r0,r1 in bands(al[:,c0:c1+1].any(1)):
            emit(f"{f[:-1]}_{k}", a, c0,c1,r0,r1); k+=1
for f in ["bar","fountain"]:
    a=np.array(Image.open(D+f+".png")); al=a[...,3]>0
    ys,xs=np.nonzero(al); emit(f, a, xs.min(),xs.max(),ys.min(),ys.max())
json.dump(pieces, open(O+"pieces.json","w"), indent=1)
for p in pieces: print(p)
