"""Independent exact conditional terminal composition audit."""
from pathlib import Path
import sys,json
from fractions import Fraction
from math import prod
from model import ROOT,HERE,sha,req
A=ROOT/'qos-nexus-qec-r3/audit';sys.path.insert(0,str(A))
from baseline import matrix,F
from core import tail,out,enc
def main():
 d=ROOT/'qos-nexus-qec-r5/composition/optimized';f=d/'certificate.json';r=json.loads(f.read_text())
 refined='refined' in sys.argv
 if refined:
    orig=r;f=d/'refined-certificate.json';r=json.loads(f.read_text());req(r['source_optimized_certificate_sha256']==sha(d/'certificate.json'),'refined parent');r={**orig,**r}
 req(r['campaign_id']==json.loads((d.parent.parent/'campaign.json').read_text())['problem_id'],'campaign')
 q0={}
 for b in 'xz':
    p=r['inner_pins'][b];g=ROOT/f'qos-nexus-qec-r5/certificate/optimized-graph-{b}13.json';h=ROOT/f'qos-nexus-qec-r5/certificate/optimized-{b}13.json'
    req(sha(g)==p['graph_sha256'] and sha(h)==p['bound_sha256'],'inner pinned')
    gr=json.loads(g.read_text());z=json.loads(h.read_text())
    req(p['noise_locations']==z['physical_location_census'] and p['circuit_sha256']==gr['circuit_sha256'],'inner model')
    req(F(p['bound'])==Fraction(z['per_memory_upper']),'inner exact bound')
    q0[b]=F(p['bound'])
 req(r['flag_contract']['actual_no_flag'] is True and F(r['flag_contract']['flag_probability'])==0,'no erasure oracle')
 for b in 'xz':req(F(r['flag_contract']['unflagged_error_upper'][b])==q0[b],'unflagged error')
 mats={};blocks=capacity=target=checks=0;upper={b:Fraction(0)for b in 'xz'}
 for t in r['tiles']:
    q={b:out(q0[b],r['rounding_scale'])for b in 'xz'};ns=[];ks=[]
    for c in t['components']:
        p=d/(c['tag']+'-matrix.json');g=d/(c['tag']+'-decoder.txt')
        req(sha(p)==c['matrix_sha256']and sha(g)==c['decoder_sha256'],'outer source pins')
        if c['tag'] not in mats:mats[c['tag']]=matrix(p)
        m=mats[c['tag']];req(all(m[k]==c[k]for k in ('n','k','t'))and c['distance_lower']==2*m['t']+1,'code')
        ns.append(m['n']);ks.append(m['k'])
        for b in 'xz':
            req(q[b]==F(c['upper_in'][b]),'stage input')
            q[b]=tail(m['n'],m['t'],q[b],r['rounding_scale']);req(q[b]==F(c['upper_out'][b]),'tail')
    n,k=prod(ns),prod(ks);req(n==t['inner_blocks']and k==t['capacity'] and n-k==t['outer_ideal_checks'],'tile allocation')
    req(0<=t['target_logical']<=k,'target tile')
    blocks+=n;capacity+=k;target+=t['target_logical'];checks+=n-k
    for b in 'xz':req(q[b]==F(t['basis_upper'][b]),'tile upper');upper[b]+=q[b]
 req((blocks,capacity,target,checks)==(r['inner_blocks'],r['logical_capacity'],r['target_logical'],r['unpriced_outer_encoding_checks']),'resource counters')
 req(target==10_000_000 and all(upper[b]==F(r['upper_by_basis'][b])for b in 'xz')and sum(upper.values())==F(r['joint_upper']),'composition exact')
 # Each d13 rotated patch uses d² data and d²-1 check ancillas.
 req(r['physical_inner_slots']==blocks*(2*13**2-1),'physical inner slots')
 result=dict(passed=True,producer_receipt_sha256=sha(f),inner_bound_source_pins=r['inner_pins'],outer_matrices=len(mats),inner_blocks=blocks,physical_inner_slots=r['physical_inner_slots'],unpriced_outer_encoding_checks=checks,logical_capacity=capacity,joint_upper=sum(upper.values()),conditional_only=True,target_1e_minus_23_met_conditionally=sum(upper.values())<=Fraction(1,10**23),scope='Only conditional ideal outer state preparation and terminal classical outer recovery, disjoint independently noisy surface inner memories. No outer encoding/prep/extraction physical fault budget, no flags, no fully fault-tolerant logical circuit, no hardware claim. Reusing an independently normalized single-memory upper bound, not interpreting software samples as extreme tail.')
 (HERE/('composition-refined-independent.json'if refined else 'composition-optimized-independent.json')).write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result),indent=2))
if __name__=='__main__':main()
