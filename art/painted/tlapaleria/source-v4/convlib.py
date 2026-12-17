import sys, json, numpy as np
from PIL import Image
def lab(rgb):
    c=rgb/255.0; c=np.where(c>0.04045,((c+0.055)/1.055)**2.4,c/12.92)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    xyz=c@M.T/np.array([0.9505,1,1.089]); f=np.where(xyz>0.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def snap(img):
    a=np.asarray(img.convert('RGB'),float); L=lab(a)
    d=((L[...,None,:]-VL)**2).sum(-1); idx=d.argmin(-1); return idx
def despeckle(idx,passes=1):
    for _ in range(passes):
        p=np.pad(idx,1,mode='edge'); n=[p[:-2,1:-1],p[2:,1:-1],p[1:-1,:-2],p[1:-1,2:]]
        lone=np.all([idx!=k for k in n],0)
        # replace by most common neighbour
        st=np.stack(n,-1); out=idx.copy()
        for y,x in zip(*np.nonzero(lone)):
            v,c=np.unique(st[y,x],return_counts=True); out[y,x]=v[c.argmax()]
        idx=out
    return idx
