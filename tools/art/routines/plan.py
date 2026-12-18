import sys, json, numpy as np, heapq
sys.path.insert(0, __import__('os').path.dirname(__file__))
from mask import section
class Planner:
    def __init__(self,name,margin=5):
        self.full,self.img,self.doc=section(name)
        m=self.full.copy()
        for _ in range(margin):
            e=m.copy(); e[1:,:]&=m[:-1,:]; e[:-1,:]&=m[1:,:]; e[:,1:]&=m[:,:-1]; e[:,:-1]&=m[:,1:]; m=e
        self.safe=m
    def off(self,a,b,m=None):
        m=self.full if m is None else m
        n=int(max(abs(b[0]-a[0]),abs(b[1]-a[1])))+1
        xs=np.linspace(a[0],b[0],n).round().astype(int); ys=np.linspace(a[1],b[1],n).round().astype(int)
        ok=(ys>=0)&(ys<m.shape[0])&(xs>=0)&(xs<m.shape[1])
        return int((~ok).sum()+ (~m[ys[ok],xs[ok]]).sum())
    def snap(self,p,m=None):
        m=self.safe if m is None else m
        x,y=p
        if m[y,x]: return (x,y)
        ys,xs=np.nonzero(m); d=(xs-x)**2+(ys-y)**2; i=d.argmin(); return (int(xs[i]),int(ys[i]))
    def path(self,a,b,G=4):
        try:
            return self._path(a,b,G,self.safe)
        except SystemExit:
            return self._path(a,b,2,self.safe)
    def _path(self,a,b,G,s):
        a=tuple(a); b=tuple(b)
        if self.off(a,b,self.safe)==0 or self.off(a,b)==0: return [b]
        H,W=s.shape
        sa=self.snap(a,s); sb=self.snap(b,s)
        st=(sa[0]//G,sa[1]//G); gl=(sb[0]//G,sb[1]//G)
        g=s[:H//G*G,:W//G*G].reshape(H//G,G,W//G,G).all(axis=(1,3))
        def ok(c): 
            x,y=c; return 0<=x<g.shape[1] and 0<=y<g.shape[0] and g[y,x]
        dist={st:0}; prev={}; pq=[(0,st)]
        nb=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
        while pq:
            d,c=heapq.heappop(pq)
            if c==gl: break
            if d>dist[c]: continue
            for dx,dy in nb:
                n=(c[0]+dx,c[1]+dy)
                if not ok(n) and n!=gl: continue
                nd=d+(1.414 if dx and dy else 1)
                if nd<dist.get(n,1e9): dist[n]=nd; prev[n]=c; heapq.heappush(pq,(nd,n))
        if gl not in prev and gl!=st: raise SystemExit(f'no path {a}->{b}')
        cells=[gl]
        while cells[-1]!=st: cells.append(prev[cells[-1]])
        pts=[a]+[(c[0]*G+G//2,c[1]*G+G//2) for c in reversed(cells[1:-1])]+[b]
        # string pull on full mask with slack 0
        out=[]; i=0
        while i<len(pts)-1:
            j=len(pts)-1
            while j>i+1 and self.off(pts[i],pts[j])>0: j-=1
            out.append(pts[j]); i=j
        return [tuple(int(v) for v in p) for p in out]
