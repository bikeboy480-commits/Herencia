import sys, numpy as np
from PIL import Image
from pathlib import Path
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def half(a):
    # mode of each 2x2 block (ties -> top-left)
    h, w = a.shape[0]//2, a.shape[1]//2
    blk = [a[dy::2, dx::2][:h,:w] for dy,dx in ((0,0),(0,1),(1,0),(1,1))]
    key = [(b[...,0].astype(np.int64)<<24)|(b[...,1].astype(np.int64)<<16)|(b[...,2].astype(np.int64)<<8)|b[...,3] for b in blk]
    cnt = [sum((key[i]==key[j]) for j in range(4)) for i in range(4)]
    best = np.zeros((h,w),int); bc = cnt[0].copy()
    for i in range(1,4):
        m = cnt[i] > bc; best[m] = i; bc[m] = cnt[i][m]
    o = np.zeros((h,w,4),np.uint8)
    for i in range(4): o[best==i] = blk[i][best==i]
    return o
import sys as _s
for f in _s.argv[3:] or ["cafe-full","cafe-base","bar","booths","tables","fountain","hanging"]:
    a = np.array(Image.open(src/f"{f}.png").convert("RGBA"))
    if f == "hanging":
        mag = (a[...,0]==255)&(a[...,1]==0)&(a[...,2]==255); a[mag] = 0
    o = half(a); o[o[...,3]<128] = 0; o[o[...,3]>=128,3] = 255
    Image.fromarray(o).save(out/f"{f}.png")
    ys,xs = np.nonzero(o[...,3]); print(f, o.shape, (xs.min(),ys.min(),xs.max(),ys.max()) if len(xs) else None)
