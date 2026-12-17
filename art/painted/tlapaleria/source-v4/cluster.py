import sys, numpy as np
from PIL import Image
sys.path.insert(0,'/tmp/tl2s'); sys.path.insert(0,'tools/validator')
from convlib import lab
from herencia_validator.edges import _hue_sat
new=np.array(Image.open(sys.argv[1]).convert('RGB')).astype(int); old=np.array(Image.open(sys.argv[2]).convert('RGB')).astype(int)
keepn=int(sys.argv[4]); Y=176
img=new.copy(); img[Y:]=old[Y:]
px=img.reshape(-1,3); cols,inv,cnt=np.unique(px,axis=0,return_inverse=True,return_counts=True)
h,s=_hue_sat(cols.astype(float)); fam=np.where(s>0.15,(h*12).astype(int)%12,-1)
keep=np.zeros(len(cols),bool)
for f in set(fam):
    idx=np.nonzero(fam==f)[0]
    if f==-1: keep[idx]=True; continue
    keep[idx[np.argsort(-cnt[idx])[:keepn]]]=True
# never touch colours only used below Y (old floor)
toprows=np.unique(new[:Y].reshape(-1,3),axis=0)
CL=lab(cols.astype(float)); mp=np.arange(len(cols))
for i in np.nonzero(~keep)[0]:
    cand=np.nonzero(keep&(fam==fam[i]))[0]
    mp[i]=cand[((CL[cand]-CL[i])**2).sum(1).argmin()]
out=cols[mp[inv.ravel()]].reshape(img.shape)
out[Y:]=old[Y:]
Image.fromarray(out.astype(np.uint8)).convert('RGBA').save(sys.argv[3])
