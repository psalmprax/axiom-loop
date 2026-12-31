import itertools,json,math,os,unittest,gzip
from pathlib import Path
from research.constantterm_bridge.registry import index,subset_rank,subset_unrank,bounds,owner,require_exact_coverage,GROUPS,ALIAS,sha,canon
P=Path(__file__).resolve().parents[1]/'runs/constantterm-r1/headlines.json.gz'
class ConstantTermRegistryTests(unittest.TestCase):
    def test_pinned_inventory_and_aliases(self):
        x=json.loads(gzip.decompress(P.read_bytes()));h=x['headlines'];self.assertEqual(len(h),29);self.assertEqual(x['total_comparator_names'],3858);self.assertEqual(len(x['auxiliary_names']),3829)
        self.assertEqual(len({t['name']for t in h}),29);self.assertEqual(sum(t['kind']=='alias-conjunction'for t in h),5)
        self.assertEqual({t['name']for t in h},{'Results.'+t for a in GROUPS.values()for t in a})
        self.assertEqual(x['auxiliary_name_sha256'],sha(canon(x['auxiliary_names'])))
        for t in h:self.assertEqual(t['alias_dependencies'],['Results.'+d for d in ALIAS.get(t['name'].split('.',1)[1],())])
    def test_exhaustive_small_combinadic(self):
        for n in range(5,11):
            c=list(itertools.combinations(range(n),5));r={subset_rank(s,n)for s in c}
            self.assertEqual(r,set(range(math.comb(n,5))))
            for i in r:self.assertEqual(subset_rank(subset_unrank(i,n),n),i)
    def test_large_mutually_exclusive_shards(self):
        n=math.comb(3858,5);w=10**13
        self.assertEqual(n,7104012780061176)
        for i in (0,1,100,1234567,w-2,w-1):
            a,b=bounds(n,w,i);self.assertLess(a,b);self.assertEqual(owner(n,w,a),i);self.assertEqual(owner(n,w,b-1),i)
            if i+1<w:self.assertEqual(bounds(n,w,i+1)[0],b)
    def test_refuse_missing_duplicate_unknown(self):
        for x in (['a'],['a','a'],['a','c']):
            with self.assertRaises(ValueError):require_exact_coverage(['a','b'],x)
        self.assertTrue(require_exact_coverage(['a','b'],['b','a']))
    @unittest.skipUnless(os.environ.get('CONSTANTTERM_CHALLENGE')and os.environ.get('CONSTANTTERM_COMPARATOR'),'external pinned source not supplied')
    def test_actual_external_source(self):
        x=index(Path(os.environ['CONSTANTTERM_CHALLENGE']),Path(os.environ['CONSTANTTERM_COMPARATOR']));self.assertEqual(canon(x),gzip.decompress(P.read_bytes()))
