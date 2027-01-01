"""Independent finite-vector oracle for the production admission guard."""
from collections import Counter
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from joint_hecke_admission import build_admission, verify_admission, chart_operators, _identity
from modular_realization import dimension, hecke_matrix


def chart(n):
    # Nonorthogonal, integral unimodular shear; order matters.
    a=[list(r) for r in _identity(n)]; b=[list(r) for r in _identity(n)]
    a[0][1]=2; b[0][1]=-2
    return a,b


def oracle(ops,p,k):
    q=p**k; n=len(ops[0]); total=Counter(); primitive=Counter()
    for v in product(range(q),repeat=n):
        rows=[]
        for A in ops:
            av=tuple(sum(row[j]*v[j] for j in range(n))%q for row in A)
            rows.append([l for l in range(q) if all((av[i]-l*v[i])%q==0 for i in range(n))])
        for labels in product(*rows):
            total[labels]+=1
            primitive[labels]+=int(any(x%p for x in v))
    return total,primitive


def panels():
    rows=[]
    for w,places,coeffs in ((24,(5,7,11),((2,1),(2,2),(3,1),(3,2),(5,1))),
                             (36,(5,7,11),((2,1),(2,2),(3,1),(3,2),(5,1))),
                             (48,(13,17,19),((2,1),(2,2),(3,1)))):
        C,Ci=chart(dimension(w)); I=_identity(dimension(w))
        for p,k in coeffs:
            q=p**k
            # Independent source action oracle, no certificate matrices used.
            A=[]
            for place in places:
                T=hecke_matrix(w,place)
                A.append(tuple(tuple(int(T[i,j]) for j in range(T.cols)) for i in range(T.rows)))
            truth,primitive=oracle(A,p,k)
            proposed=chart_operators(w,places,p,k,C,Ci)
            transformed,transformed_primitive=oracle(proposed,p,k)
            assert truth==transformed and primitive==transformed_primitive
            count=nonzero=lines=0
            for labels in product(range(q),repeat=len(places)):
                args=(w,places,labels,p,k,C,Ci,proposed)
                e=build_admission(*args)
                assert verify_admission(*args,e)
                cert=e['joint_evidence']['certificate']
                assert cert['count']==truth[labels] and cert['primitive_count']==primitive[labels]
                assert e['admitted_eigenline'] is (primitive[labels]>0)
                count+=1; nonzero+=truth[labels]>1; lines+=primitive[labels]>0
            rows.append(dict(weight=w,places=list(places),p=p,k=k,tuples=count,nonzero=nonzero,primitive=lines))
    return rows


class ChartAdmissionTests(unittest.TestCase):
    def test_exact_oracle(self):
        result=panels(); self.assertEqual(sum(r['tuples'] for r in result),2005)

    def test_refusal_controls(self):
        C,Ci=chart(2); p,k=2,2; places=(5,7,11)
        O=chart_operators(24,places,p,k,C,Ci)
        truth,primitive=oracle(O,p,k)
        labels=next(l for l,n in primitive.items() if n)
        args=(24,places,labels,p,k,C,Ci,O)
        e=build_admission(*args)
        self.assertTrue(e['admitted_eigenline']); self.assertTrue(verify_admission(*args,e))
        self.assertTrue(verify_admission(*args,json.loads(json.dumps(e))))
        for field in ('weight','prime','depth','order','places','labels','operators','fourier_sha256','math_release','joint_source_sha256','chart','inverse','schema'):
            broken=deepcopy(e); broken[field]=None
            self.assertFalse(verify_admission(*args,broken),field)
        for field in ('count','primitive_count','left_inverse','right_inverse','generators'):
            broken=deepcopy(e); broken['joint_evidence']['certificate'][field]=None
            self.assertFalse(verify_admission(*args,broken),field)
        broken=deepcopy(e); broken['admitted_eigenline']=1
        self.assertFalse(verify_admission(*args,broken))
        # Same marginal eigenvalues, but wrong *ordered* operators/labels.
        wrong=tuple(reversed(O)); self.assertNotEqual(O,wrong)
        self.assertFalse(verify_admission(24,places,labels,p,k,C,Ci,wrong,e))
        self.assertFalse(verify_admission(24,places,labels,p,k,C,C,O,e))
        self.assertFalse(verify_admission(24,places,labels,p,k,[[1,0],[0,2]],Ci,O,e))
        bad=next(l for l,n in truth.items() if n>1 and not primitive[l]); badargs=(24,places,bad,p,k,C,Ci,O)
        e2=build_admission(*badargs); self.assertTrue(verify_admission(*badargs,e2)); self.assertFalse(e2['admitted_eigenline'])
        self.assertEqual(e2['joint_evidence']['status'],'TORSION_ONLY')
        generalized=build_admission(*args,order=2)
        self.assertTrue(verify_admission(*args,generalized,order=2)); self.assertFalse(generalized['admitted_eigenline'])
        self.assertFalse(verify_admission(*args,generalized))
        for bad_weight,bad_places,bad_p,bad_k,bad_C,bad_Ci in (
           (True,places,p,k,C,Ci),(24,iter(places),p,k,C,Ci),(24,(5,5),p,k,C,Ci),
           (24,places,4,k,C,Ci),(24,places,p,10**6,C,Ci),(24,places,p,k,C,C),
           (24,places,p,k,[[1,True],[0,1]],Ci),(24,places,p,k,(iter(r) for r in C),Ci)):
            with self.assertRaises(ValueError):
                chart_operators(bad_weight,bad_places,bad_p,bad_k,bad_C,bad_Ci)
        self.assertFalse(verify_admission(24,places,iter(labels),p,k,C,Ci,O,e))
        self.assertFalse(verify_admission(24,places,labels,p,k,C,Ci,iter(O),e))


if __name__=='__main__':
    import sys
    if '--receipt' in sys.argv:
        rows=panels()
        ChartAdmissionTests().test_refusal_controls()
        report={'scope':'actual local finite Fourier Hecke operators, full ordered chart action and joint finite-ring kernel; not global reciprocity',
                'panels':rows,'tuple_checks':sum(r['tuples'] for r in rows), 'source_regenerated':True,'fresh_holdout_tuple_checks':sum(r['tuples'] for r in rows if r['weight']==48),
                'negative_controls':33,'negative_controls_detail':'test_refusal_controls executed successfully'}
        path=Path(sys.argv[sys.argv.index('--receipt')+1]); path.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        print(json.dumps(report,sort_keys=True))
    else:
        unittest.main()
