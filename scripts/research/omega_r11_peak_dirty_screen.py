"""Optimistic registered *dirty* borrowing screen at one certified peak.
Uses actual KMB operand bytes, including controls and conditional operands.
Untouched != clean; no rewrite is emitted or presumed safe. A zero-ending
scratch lifetime may still have nontrivial dependence on an initially dirty bit.
"""
import argparse,json,struct
from pathlib import Path
import numpy as np
from omega_r9_prune_clean import parse,sha

def matching(rows):
    owners={}
    def augment(i,seen):
        for q in rows[i]:
            if q in seen:continue
            seen.add(q)
            if q not in owners or augment(owners[q],seen):
                owners[q]=i;return True
        return False
    for i in sorted(rows,key=lambda i:(len(rows[i]),i)):augment(i,set())
    return {i:q for q,i in owners.items()}

def scan(source,scratch,gate):
    h,counts,endreg,secs,nq=parse(source)
    fixed=set();nr=struct.unpack_from('<I',h,28)[0]
    with source.open('rb') as f:
        f.seek(104)
        for _ in range(nr):
            k,n=struct.unpack('<QQ',f.read(16));d=f.read(n);s,m=struct.unpack_from('<II',d)
            if k!=0 or n!=8+s+4*m:raise ValueError('register framing')
            fixed.update(v&0x7fffffff for v in struct.unpack_from('<'+'I'*m,d,8+s) if v&0x80000000)
        if f.tell()!=endreg:raise ValueError('register framing')
    rows=[r for r in scratch if r[1]<=gate<r[2]]
    if not rows or len({r[0] for r in rows})!=len(rows):raise ValueError('peak rows')
    lo=min(r[1] for r in rows);hi=max(r[2] for r in rows)
    op=np.memmap(source,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    arity=(op[lo:hi]&48)//16
    cols={k:np.memmap(source,dtype='<u4',mode='r',offset=secs[k][0],shape=(secs[k][1]//4,)) for k in range(2,8)}
    touches={q:[] for q in fixed}
    for size,ks in ((1,[7]),(2,[5,6]),(3,[2,3,4])):
        prior=sum(int(np.count_nonzero((op[i:min(lo,i+(1<<22))]&48)==16*size)) for i in range(0,lo,1<<22))
        loc=np.flatnonzero(arity==size)+lo
        for k in ks:
            for t,q in zip(loc,cols[k][prior:prior+len(loc)],strict=True):
                if int(q) in touches:touches[int(q)].append(int(t))
    touched={q:np.asarray(sorted(v),dtype=np.int64) for q,v in touches.items()}
    edges={i:[q for q,ts in sorted(touched.items()) if np.searchsorted(ts,a)==np.searchsorted(ts,b)] for i,(_,a,b,_) in enumerate(rows)}
    all_matches=matching(edges);zero_matches=matching({i:v for i,v in edges.items() if rows[i][3]=='ZERO'})
    def report(assign):
        return {'match_count':len(assign),'hypothetical_scratch_remaining_at_witness':len(rows)-len(assign),
                'assignments':[{'scratch':rows[i],'untouched_registered':q} for i,q in sorted(assign.items())]}
    return {'status':'OPTIMISTIC_SINGLE_PEAK_DIRTY_BORROW_SCREEN','source_sha256':sha(source),'gate':gate,'fixed_registers':len(fixed),'scratch_live':len(rows),
            'interval_range':[lo,hi],'all_lifetime_types':report(all_matches),'zero_ending_only':report(zero_matches),
            'rows':[{'scratch':r,'untouched_registered_count':len(edges[i])} for i,r in enumerate(rows)],
            'real_dirty_rewrite_verified':False,'global_feasibility_claimed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('gate',type=int);p.add_argument('out',type=Path);a=p.parse_args()
    rows=[(int(w),int(l),int(r),k) for w,l,r,k in map(str.split,a.lifetimes.read_text().splitlines())]
    a.out.write_text(json.dumps(scan(a.source,rows,a.gate),indent=2)+'\n')
