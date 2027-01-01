"""Proof-carrying adjacent inverse cancellation for the bounded gate dialect.
This preserves the full unitary, not only its terminal measurement distribution.
No approximate, cross-wire, or unverified rewrites are admitted.
"""
from .language import Program, ARITY, canonical
import hashlib

INVERSE={**{g:g for g in ARITY if g not in ('S','SDG','T','TDG')}, 'S':'SDG','SDG':'S','T':'TDG','TDG':'T'}

def optimize(program):
    if type(program) is not Program:raise ValueError('validated Program required')
    stack=[]; cancelled=[]
    for i,g in enumerate(program.gates):
        if stack and INVERSE[stack[-1][1][0]]==g[0] and stack[-1][1][1:]==g[1:]:
            previous,_=stack.pop();cancelled.append([previous,i])
        else:stack.append((i,g))
    result=Program(program.name,program.width,tuple(g for _,g in stack),program.copies)
    proof={'schema':'nexus-q/inverse-cancellation/1','original_sha256':program.digest,'optimized_sha256':result.digest,
           'cancelled_pairs':cancelled,'retained_indices':[i for i,_ in stack]}
    verify(program,result,proof)
    return result,proof

def verify(before,after,proof):
    """Independent ordered replay: each pair must be adjacent at deletion time."""
    if type(before) is not Program or type(after) is not Program or type(proof) is not dict:raise ValueError('proof inputs')
    if set(proof)!={'schema','original_sha256','optimized_sha256','cancelled_pairs','retained_indices'} or proof['schema']!='nexus-q/inverse-cancellation/1' or proof['original_sha256']!=before.digest or proof['optimized_sha256']!=after.digest:raise ValueError('proof identity')
    if (before.name,before.width,before.copies)!=(after.name,after.width,after.copies):raise ValueError('interface changed')
    indices=list(range(len(before.gates)))
    pairs=proof['cancelled_pairs']
    if type(pairs) is not list or len(pairs)>len(indices)//2:raise ValueError('proof budget')
    for pair in pairs:
        if type(pair) is not list or len(pair)!=2 or any(type(i) is not int or i not in indices for i in pair):raise ValueError('invalid deletion')
        i,j=pair; pos=indices.index(i)
        if pos+1>=len(indices) or indices[pos+1]!=j:raise ValueError('nonadjacent deletion')
        a,b=before.gates[i],before.gates[j]
        # Independent rule form: explicit known involutions or reciprocal phase gates.
        involutions={'H','X','Y','Z','CX','CZ','SWAP','CCX','CCZ'}
        if a[1:]!=b[1:] or not ((a[0]==b[0] and a[0] in involutions) or {a[0],b[0]} in ({'S','SDG'},{'T','TDG'})):
            raise ValueError('noninverse gate pair')
        del indices[pos:pos+2]
    retained=proof['retained_indices']
    if type(retained) is not list or any(type(i) is not int for i in retained) or indices!=retained or tuple(before.gates[i] for i in indices)!=after.gates:raise ValueError('retention mismatch')
    return {'status':'passed','scope':'full unitary exact inverse identities','gates_before':len(before.gates),'gates_after':len(after.gates),'proof_sha256':hashlib.sha256(canonical(proof)).hexdigest()}
