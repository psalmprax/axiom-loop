"""Independent finite checks for R12 traversal and physical-model additions."""
import itertools,json,os,random,subprocess,unittest
from pathlib import Path
from axiom_gtc import hardware_joint_search as g
from apedp_dyn.nexus_hardware_r11 import verify_css_exact
from run_orbits import tasks,summary
from scientia_x.hardware_rank_space import interval,owner
from physical_search import route_network,overlaps,stress,native,source_path,read_binary,relax,convert
from nexus_hardware_r12_control import Pulse,coherent,scenarios,open_system,metrics
from nexus_hardware_r11_control import Exchange,simulate
import numpy as np

def span(rows):
    v={0}
    for r in rows:v|={a^r for a in v}
    return v
def distance(n,x,z):
    sx=span(x);sz=span(z)
    def d(s,t):
        return min(w.bit_count() for w in range(1,1<<n) if w not in s and all((w&r).bit_count()%2==0 for r in t))
    return d(sx,z),d(sz,x)
def permute(code,perm):return [sum(((v>>i)&1)<<j for j,i in enumerate(perm)) for v in code]

class R12(unittest.TestCase):
    def test_exact_orbit_small(self):
        # Exhaustive labeled n7 code screen, no producer's quotient or BFS.
        # All positive labeled ranks must map to a generated double-lex representative.
        observed=set();labeled=0
        for rank in range(g.size(7)):
            x,z=g.systematic(7,rank);dx,dz=distance(7,x,z)
            if min(dx,dz)<3:continue
            labeled+=1
            r=3;A=[i>>r for i in x];b=rank>>(r*(r+1));k=b.bit_count()
            assert k>=2
            cand=[]
            for p in itertools.permutations(range(r)):
                if sum((b>>j&1)<<i for i,j in enumerate(p))!=(1<<k)-1:continue
                rows=sorted(sum((a>>j&1)<<i for i,j in enumerate((*p,r))) for a in A)
                cand.append(tuple(rows))
            rows=min(cand)
            cr=((1<<k)-1)<<(r*(r+1))
            cr|=sum(a<<(i*(r+1)) for i,a in enumerate(rows))
            observed.add(cr)
        root=Path(os.environ["R12_ORBITS"])
        generated=set()
        for r,k,f in tasks():
            if r!=3:continue
            d=json.loads((root/f"{r}-{k}-{f}.json").read_text())
            self.assertTrue(d["complete"]);generated.update(c["rank"] for c in d["candidates"])
        self.assertEqual(observed,generated)
        self.assertGreater(labeled,1)
        print("n7 exact labeled valid",labeled,"canonical representatives",len(observed))
    def test_witnesses(self):
        import hashlib,collections,lzma
        here=Path(__file__).parent
        s=json.loads((here/"evidence/orbit-summary.json").read_text())
        self.assertEqual(s["source_sha256"],hashlib.sha256((here/"css_orbits.cpp").read_bytes()).hexdigest())
        ts=set(tasks());done=set()
        hist=collections.Counter()
        receipts=[]
        for f,v in s["prefix_receipt_files"].items():
            data=(here/"evidence"/f).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),v["sha256"])
            part=json.loads(data);self.assertEqual(len(part),v["tasks"]);receipts.extend(part)
        for d in receipts:
            t=(d["r"],d["k"],d["first"]);self.assertIn(t,ts);self.assertNotIn(t,done);done.add(t)
            self.assertTrue(d["complete"] and d["legal"]);self.assertEqual(d["leaves"],d["valid"]+d["z_rejected"])
            self.assertEqual(d["valid"],sum(v[2] for v in d["distances"]))
            for a,b,n in d["distances"]:hist[2*d["r"]+1,a,b]+=n
        self.assertEqual(done,ts)
        self.assertEqual(sum(hist.values()),s["valid_representatives"])
        self.assertEqual([list(k)+[v] for k,v in sorted(hist.items())],s["distance_histogram"])
        self.assertEqual(s["rank_universe"],g.domain())
        self.assertEqual(s["covered_rank_span"],g.domain())
        self.assertEqual(s["fully_orbit_covered_virtual_assignments"],10**13)
        for c in s["minimum_edge_witnesses"]:
            v=g.certify(c)
            self.assertEqual((v["dx"],v["dz"]),(c["dx"],c["dz"]))
            verify_css_exact(v["n"],v["sx"],v["sz"],v["k"],v["dx"],v["dz"])
        for f,v in json.loads((here/"evidence/binary-manifest.json").read_text()).items():
            data=(here/"binaries"/f).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),v["xz_sha256"])
            self.assertEqual(hashlib.sha256(lzma.decompress(data)).hexdigest(),v["qpy_sha256"])
        c=json.loads((here/"evidence/confirm.json").read_text())
        self.assertTrue(c["admission"])
        self.assertTrue(all(x["separated"] and x["projected_bound_improves"] for x in c["comparisons"]))
    def test_partition(self):
        # exact small integer brute force establishes interval end convention
        for total in range(20,41):
            for m in range(2,12):
                q,r=divmod(total,m);cut=(q+1)*r
                for a,b in [(0,total),(1,total-2),(cut//2,min(total,cut+3)),(cut,total)]:
                    if a>=b:continue
                    n=0
                    for lo,hi,width in ((0,cut,q+1),(cut,total,q)):
                        x,y=max(a,lo),min(b,hi)
                        if x<y:n+=max(0,(y-lo)//width-((x-lo+width-1)//width))
                    self.assertEqual(n,sum(a<=interval(total,i,m)[0] and interval(total,i,m)[1]<=b for i in range(m)))
    def test_routes_stress(self):
        net=route_network(1,0,50000)
        ids,_,paths,count,cost=net
        from topology import network,verify_bridge
        old=network()
        for a,b in paths:
            verify_bridge(paths[a,b]);self.assertEqual(paths[a,b],paths[b,a][::-1])
            self.assertGreater(count[a,b],0)
            self.assertEqual(cost[a,b],cost[b,a])
        qc=relax(read_binary(source_path(1,"z")),"all");c=convert(qc,native("z",3))
        self.assertTrue(all(0<=v<=1+1e-10 for v in overlaps(qc)))
        s=stress(c,qc)
        self.assertEqual(s.without_noise(),c.without_noise())
        self.assertEqual(s.num_detectors,c.num_detectors)
    def test_control(self):
        sc=scenarios(np.random.default_rng(23),3)
        p=Pulse()
        f,l=coherent(p,sc,96)
        for i,s in enumerate(sc):
            q=simulate(Exchange(24,"flat",.995,0.),*s[:4],steps=96)
            self.assertAlmostEqual(q["infidelity"],f[i],places=11)
            self.assertAlmostEqual(q["leakage"],l[i],places=11)
        sc[:,4:]=1e20
        a=open_system(p,sc,96);b=metrics((f,l))
        for k in a:self.assertAlmostEqual(a[k],b[k],places=9)
if __name__=="__main__":unittest.main()
