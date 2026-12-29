"""Assembly controls independent of the archived proof programs."""
from pathlib import Path
import tempfile,sys,unittest
from test_axiom_r39plus_linear import kmb,cx,delta
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_r39plus_merge import splice

class TestMerge(unittest.TestCase):
 def test_valid_combined_and_neg_preservation(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);src=p/'src';out=p/'out';mask=p/'mask';lcx=p/'lcx.lcx';drop=p/'drop.tsv'
   # NEG, a dead classical store, a certified cancelling CX pair, and a
   # placeholder proved-zero CCX. The assembler validates syntax/indexes;
   # the independent semantic proofs are separate.
   kmb(src,[(0,(),0,0),(64,(),0,0),cx(0,1),cx(0,1),(49,(0,1,2),0,0)])
   mask.write_bytes(bytes([0,1,0,0,0]));delta(lcx,[(2,4,[])]);drop.write_text('4 DROP 49 0 1 2\n')
   r=splice(src,out,mask,drop,lcx);self.assertEqual(r['candidate_counts'][0],1);self.assertEqual(r['candidate_counts'][1],0)
   expected=p/'expected';kmb(expected,[(0,(),0,0)]);self.assertEqual(out.read_bytes(),expected.read_bytes())
 def test_negative_controls(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);src=p/'src';mask=p/'mask';lcx=p/'lcx.lcx';drop=p/'drop';kmb(src,[(0,(),0,0),(64,(),0,0),cx(0,1),cx(0,1)])
   mask.write_bytes(bytes([1,0,0,0]));delta(lcx,[(2,4,[])])
   with self.assertRaises(ValueError):splice(src,p/'bad-neg',mask,None,lcx)
   mask.write_bytes(bytes([0,0,0,0]));drop.write_text('2 DROP 33 0 1\n')
   with self.assertRaises(ValueError):splice(src,p/'bad-overlap',mask,drop,lcx)
   delta(lcx,[(1,4,[])])
   with self.assertRaises(ValueError):splice(src,p/'bad-crossing',mask,None,lcx)
if __name__=='__main__':unittest.main()
