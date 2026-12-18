import sys, json, math
sys.path.insert(0, __import__('os').path.dirname(__file__))
from plan import Planner
R='/home/user/herencia/content/village_greybox/routines/'

class Author:
    def __init__(self, section, places):
        self.P=Planner(section,margin=3)
        self.pl={}
        for k,v in places.items():
            s=self.P.snap(tuple(v))
            assert math.dist(s,v)<=6,(k,v,s)
            self.pl[k]=s
    def pt(self,x): return tuple(self.pl[x]) if isinstance(x,str) else self.P.snap(tuple(x))
    def phase(self, frm, steps, loop=False, free=False):
        """free: the list starts wherever the last part of the day left the person, so its first walk is
        just the destination (the engine finds the way); later walks are planned leg by leg."""
        at=self.pt(frm); out=[]; first=None
        for st in steps:
            if st[0]=='go':
                t=self.pt(st[1])
                if free and first is None:
                    out.append(['go',list(t)]); at=t; first=t; continue
                for p in self.P.path(at,t): out.append(['go',list(p)])
                at=t
                if first is None: first=t
            else: out.append(list(st))
        if loop and first is not None and at!=self.pt(frm):
            for p in self.P.path(at,self.pt(frm)): out.append(['go',list(p)])
        return out
    def check(self, person):
        # straight legs from the start (day) and consecutive points everywhere
        bad=[]
        for ph,steps in person['routine'].items():
            at=tuple(person['start']) if ph=='day' else None
            for s in steps:
                if s[0]=='go':
                    if at is not None and self.P.off(at,tuple(s[1]))>0: bad.append((person['id'],ph,at,s[1],self.P.off(at,tuple(s[1]))))
                    at=tuple(s[1])
        return bad

def person(pid, sprite, speed, start, routine):
    return {"id":pid,"sprite":sprite,"speed":speed,"start":list(start),"routine":routine}

def _phaseF(self, frm, steps, loop=False):
    return self.phase(frm, steps, loop, free=True)
Author.phaseF=_phaseF
