import random
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/research"))
from axiom_r38_virtual_predicate import event, prove_window, dead_proof
from axiom_ir_r4_hmr import Columns
from test_axiom_r37_commuting import kmb

def independent(events,x,measurement):
    """Separate bit-list branch simulator; include physical phase sign."""
    bits=[(x>>j)&1 for j in range(10)];cl={};s=1
    for o,qs,bit,guard,depth in events:
        if depth:raise AssertionError("fixture guard nesting")
        if guard is not None and not cl.get(guard,0):continue
        code=o&127
        if code==80:
            if measurement and bits[qs[0]]:s=-s
            bits[qs[0]]=0;cl[bit]=measurement
        elif code in (16,32,48):
            if all(bits[j] for j in qs):s=-s
        elif code in (17,33,49):
            if all(bits[j] for j in qs[:-1]):bits[qs[-1]]^=1
        elif code==34:
            bits[qs[0]],bits[qs[1]]=bits[qs[1]],bits[qs[0]]
        elif code==0:pass
        else:raise AssertionError(code)
    return bits,cl,s

class R38(unittest.TestCase):
    def check(self,win,kind,controls,uses):
        edits,_=prove_window(0,0,len(win),kind,controls,uses,win)
        out=[v for i,e in enumerate(win) for v in edits.get(i,[e])]
        for x in range(0,1<<8,2):
            for m in (0,1):
                self.assertEqual(independent(win,x,m),independent(out,x,m))
        return out
    def test_many_fanouts_measurement_and_dirty_targets(self):
        rng=random.Random(38491)
        for phase in (False,True):
            for _ in range(40):
                uses=[];win=[event(49,(1,2,0))]
                for target in rng.choices(range(3,8),k=rng.randrange(1,12)):
                    uses.append(len(win));win.append(event(32 if phase else 33,(0,target)))
                    win.append(event(17,(8,)))
                win.append(event(80,(0,),7))
                out=self.check(win,"HMR",(1,2),uses)
                self.assertLessEqual(sum((e[0]&127)==49 for e in out),1)
    def test_alias_zero_and_guard_read(self):
        d=event(33,(1,0))
        win=[d,event(49,(0,2,3)),event(32,(0,4)),d]
        self.check(win,"ZERO",(1,),[1,2])
    def test_dead_measurement_correction_and_reuse(self):
        for bad in (False,True):
            d=event(49,(1,2,0));h=event(80,(0,),1)
            win=[d,event(33,(0,3)),h]
            correction=event(160,(1,2),None,1)
            tail=[correction]+([event(144,(3,),None,1)] if bad else [])
            source=win+tail
            with tempfile.TemporaryDirectory() as t:
                path=Path(t)/"circuit"
                kmb(path,[(o,q,bit if bit is not None else guard if guard is not None else 0) for o,q,bit,guard,_ in source],n=5)
                cols=Columns(path)
                edits,_=prove_window(0,0,3,"HMR",(1,2),[1],win)
                accepted=[(0,0,3,"HMR",(1,2),[1])]
                if bad:
                    with self.assertRaises(ValueError):dead_proof(cols,accepted,edits,[(2,3,1)])
                    continue
                self.assertEqual(dead_proof(cols,accepted,edits,[(2,3,1)]),1)
                out=[v for i,e in enumerate(source) for v in edits.get(i,[e])]
                for x in range(0,32,2):
                    for m in (0,1):
                        before=independent(source,x,m);after=independent(out,x,m)
                        self.assertEqual((before[0],before[2]),(after[0],after[2]))
    def test_invalid_claims(self):
        d=event(49,(1,2,0));end=event(80,(0,),3)
        for win,uses in [
            ([d,event(17,(1,)),event(33,(0,5)),end],[2]),
            ([d,event(33,(0,3)),event(32,(3,4)),event(33,(0,3)),end],[1,3]),
            ([d,event(33,(0,3)),event(49,(0,5,7)),end],[1,2]),
            ([d,event(33,(0,3)),end],[]) ]:
            with self.assertRaises(ValueError):prove_window(0,0,len(win),"HMR",(1,2),uses,win)

if __name__=="__main__":unittest.main()
