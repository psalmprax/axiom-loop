"""Rebind exact prior R3 resource evidence, independent arithmetic and source hashes."""
from pathlib import Path
import sys,json
from fractions import Fraction
HERE=Path(__file__).parent
ROOT=HERE.parents[1]
A=ROOT/'qos-nexus-qec-r3/audit'
sys.path.insert(0,str(A))
from baseline import matrix,F,req
from core import tail,P,enc,sha,prod
TARGET=Fraction(1,10**23);N=10_000_000;BASELINE=54_270_123
def verify_baseline():
 d=ROOT/'qos-nexus-qec-r3';t=d/'block/certificate.json';r=json.loads(t.read_text())
 a=json.loads((A/'block-independent.json').read_text());native=json.loads((A/'block-native-independent.json').read_text())
 req(sha(t)==a['producer_receipt_sha256']==native['producer_certificate_sha256']=='f76cc488df575f2c4ef8e35e9765535cbbde3f8859a972f96d9a813d989c65c1','prior pinned cert')
 req(sha(d/'block/decode.cpp')==native['producer_decoder_sha256'],'prior decoder')
 mats={};joint=Fraction(0);capacity=used=data=0
 for tile in r['tiles']:
    q=P;ns=[];ks=[]
    for c in tile['components']:
        path=d/'block'/(c['tag']+'-matrix.json')
        req(sha(path)==c['matrix_sha256'],'prior matrix hash')
        # Prior matrix proof already independently replayed and pinned.
        if c['tag'] not in mats:mats[c['tag']]=matrix(path)
        v=mats[c['tag']]
        req((v['n'],v['k'],v['t'])==(c['n'],c['k'],c['t']),'component')
        req(q==F(c['input_upper']),'stage input')
        q=tail(v['n'],v['t'],q,r['rounding_scale']);req(q==F(c['output_upper']),'stage tail')
        ns.append(v['n']);ks.append(v['k'])
    nn,kk=prod(ns),prod(ks)
    req((nn,kk,2*nn-kk)==(tile['data'],tile['capacity'],tile['physical']),'tile')
    joint+=2*q;capacity+=kk;data+=nn;used+=tile['target_logical']
 req(used==N and joint==F(r['full_padded_upper'])and 2*data-capacity==BASELINE,'prior aggregate')
 return dict(passed=True,prior_certificate_sha256=sha(t),prior_independent_receipt_sha256=sha(A/'block-independent.json'),prior_independent_native_receipt_sha256=sha(A/'block-native-independent.json'),prior_joint_upper=joint,prior_physical=BASELINE,prior_data=data,prior_capacity=capacity,R4_target=TARGET,R4_target_percent=100*TARGET,prior_exceeds_target_factor=joint/TARGET,scope='Same fixed ideal destructive separate-basis endpoint, 13 independent data-noise windows and terminal readout, p=.001 per relevant fault. Whole-block induction across disjoint children; no gate noise/live memory hardware assertion.')
def main():
 x=verify_baseline();(HERE/'baseline-independent.json').write_text(json.dumps(enc(x),indent=2));print(json.dumps(enc(x),indent=2))
if __name__=='__main__':main()
