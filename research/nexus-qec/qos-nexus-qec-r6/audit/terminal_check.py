from pathlib import Path
from fractions import Fraction
import hashlib,json,subprocess
HERE=Path(__file__).parent;ROOT=HERE.parents[1];A=10**40;S=10**9
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,msg):
 if not v:raise ValueError(msg)
def verify(b):
 d=ROOT/'qos-nexus-qec-r6/certificate';p=d/f'matched-{b}41.json';r=json.loads(p.read_bytes())
 d5=ROOT/'qos-nexus-qec-r5/certificate';g=d5/f'optimized-graph-{b}41.json';q=d5/f'optimized-{b}41.json';old=json.loads(q.read_text());graph=json.loads(g.read_text())
 req(r['r5_receipt_sha256']==sha(q)and r['new_graph_sha256']==sha(g)==old['new_graph_sha256'],'source pins')
 req(r['r1_circuit_sha256']==graph['circuit_sha256']==old['r1_circuit_sha256'],'underlying circuit unchanged')
 req(r['finite_upper']==old['finite_upper'] and r['steps']==old['steps'],'same finite')
 req(r['source_sha256']==sha(d/'terminal_tail.py'),'terminal source')
 # Exact rational dominating factors, only unique number of local types.
 for num,wt,top in {(a[3],a[4],a[5])for a in graph['graph']}:
    v=Fraction(num,graph['edge_q_denominator']);a=Fraction(101,100)**wt;f=(1-v)/a+v*a
    req(Fraction(top-1,S)<f<=Fraction(top,S),'rounded graph moment')
 f=HERE/f'terminal-input-{b}.txt'
 with f.open('w')as x:
    x.write(f"{graph['vertices']} {len(graph['graph'])} {r['terminal_tail_steps']} {len(graph['boundary0'])}\n")
    x.write(' '.join(map(str,graph['boundary0']))+'\n')
    for u,v,_,_,_,w in graph['graph']:x.write(f'{u} {v} {w}\n')
 text=subprocess.check_output([str(HERE/'terminal_norm'),str(f)],text=True).splitlines()
 a,z=map(int,text[0].split());norm=[Fraction(int(x),A)for x in text[1].split()]
 req(len(norm)==16 and 0<norm[-1]<1,'norm contraction')
 factor=sum(norm)/(1-norm[-1]);req(factor==Fraction(old['tail_factor'])==Fraction(r['tail_factor']),'old factor exact')
 req(Fraction(a,A)==Fraction(r['terminal_potential_max'])and Fraction(z,A)==Fraction(r['terminal_last_vector_max']),'terminal norm exact')
 focused=Fraction(a,A)+Fraction(z,A)*factor;req(focused==Fraction(r['focused_tail_factor']),'focused factor')
 frontier=Fraction(old['tail_upper'])/factor;req((frontier*A).denominator==1,'fixed point frontier')
 tail=min(Fraction(old['tail_upper']),frontier*focused);upper=min(1,Fraction(old['finite_upper'])+tail)
 req(tail==Fraction(r['tail_upper'])and upper==Fraction(r['per_memory_upper']),'refined total exact')
 req(min(1,10_000_000*upper)==Fraction(r['one_basis_10M_union_upper']),'basis normalization')
 # Input generated from already pinned source graph, retain hash but avoid
 # duplicating large raw file in evidence independently regenerateable.
 ih=sha(f);f.unlink()
 return dict(basis=b,producer_receipt_sha256=sha(p),prior_receipt_sha256=sha(q),actual_graph_sha256=sha(g),generated_input_sha256=ih,arcs=2*len(graph['graph']),exact_terminal_128_updates=True,independent_allones_16_norm=True,per_memory_upper=str(upper),old_upper=str(Fraction(old['per_memory_upper'])),upper_display=float(upper))
def main():
 rows=[verify(b)for b in 'xz'];joint=min(1,10_000_000*sum(Fraction(x['per_memory_upper'])for x in rows))
 out=dict(passed=True,rows=rows,independent_cpp_source_sha256=sha(HERE/'terminal_norm.cpp'),joint_upper=str(joint),joint_percent=100*float(joint),target_met=joint<=Fraction(1,10**23),scope='Same actual R5 d41 native-X schedule and projected decoder, same finite path bound; independently exact terminal-focused continuation vector using GMP exact arbitrary-precision arithmetic and old all-ones tail norm. Tightening theorem only, not reduced physical observed error, no full finite transfer rerun or hardware claim.')
 (HERE/'terminal-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
