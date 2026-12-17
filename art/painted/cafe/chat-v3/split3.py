import numpy as np, json, os
from PIL import Image
from collections import deque
D="/tmp/cafework/1x3/"; O="/tmp/cafework/layers3/"; os.makedirs(O, exist_ok=True)
def comps(al):
    H,W=al.shape; lab=np.full((H,W),-1); boxes=[]
    for y,x in zip(*np.nonzero(al)):
        if lab[y,x]>=0: continue
        k=len(boxes); q=deque([(y,x)]); lab[y,x]=k; b=[x,y,x,y]
        while q:
            cy,cx=q.popleft(); b=[min(b[0],cx),min(b[1],cy),max(b[2],cx),max(b[3],cy)]
            for dy in(-1,0,1):
                for dx in(-1,0,1):
                    ny,nx=cy+dy,cx+dx
                    if 0<=ny<H and 0<=nx<W and al[ny,nx] and lab[ny,nx]<0: lab[ny,nx]=k; q.append((ny,nx))
        boxes.append(b)
    # merge overlapping boxes (grown by 1)
    grp=list(range(len(boxes)))
    def f(i):
        while grp[i]!=i: i=grp[i]
        return i
    ch=True
    while ch:
        ch=False
        for i in range(len(boxes)):
            for j in range(i+1,len(boxes)):
                a,b=boxes[f(i)],boxes[f(j)]
                inside=lambda p,q:p[0]>=q[0]-1 and p[1]>=q[1]-1 and p[2]<=q[2]+1 and p[3]<=q[3]+1
                if f(i)!=f(j) and (inside(a,b) or inside(b,a) or (min(a[2]-a[0],a[3]-a[1])<4) or (min(b[2]-b[0],b[3]-b[1])<4)) and a[0]<=b[2]+1 and b[0]<=a[2]+1 and a[1]<=b[3]+1 and b[1]<=a[3]+1:
                    r,s=f(i),f(j); grp[s]=r; boxes[r]=[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]; ch=True
    out={}
    for i in range(len(boxes)): out.setdefault(f(i),[]).append(i)
    return lab,[(boxes[r],members) for r,members in out.items()]
pieces=[]
for f in ["tables","booths","plants","bar","fountain"]:
    a=np.array(Image.open(D+f+".png")); lab,gs=comps(a[...,3]>0)
    gs.sort(key=lambda g:(g[0][3],g[0][0]))
    for k,(b,mem) in enumerate(gs):
        m=np.isin(lab,mem); o=np.zeros_like(a); o[m]=a[m]
        nm=f if f in("bar","fountain") else f"{f[:-1]}_{k}"
        Image.fromarray(o).save(O+nm+".png"); pieces.append(dict(name=nm,box=[int(v) for v in b],base_y=int(b[3])+1,px=int(m.sum())))
json.dump(pieces,open(O+"pieces.json","w"),indent=1)
for p in pieces: print(p)
