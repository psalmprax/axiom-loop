"""Globally choose cached vs in-place parity arithmetic over an ordered FF tensor.

The dynamic program considers every legal cache/in-place decision in this
restricted grammar, including retention across unused terms. A clean cached
parity register is updated via XOR of differing basis bits; all caches are
cleared after the last term. Data and arbitrary targets are always restored
except the intended product XOR. This is not a full-decoder width certificate.
"""
from axiom_loop.quantum.model import Circuit, resources
from .ff import Bilinear,CoordinateBilinear


def _degree(t):
    if isinstance(t,Bilinear): return t.field.degree
    if isinstance(t,CoordinateBilinear): return t.degree
    raise ValueError("unsupported FF tensor type")


def _basis_product(t,i,j):
    return t.field.mul(1<<i,1<<j) if isinstance(t,Bilinear) else t.basis_product(i,j)


def _bits(mask, base=0):
    return [base+i for i in range(mask.bit_length()) if mask>>i&1]


def _choices(old, desired, exists):
    # (next cache mask, use cache, number of CX)
    yield old,False,2*(desired.bit_count()-1)
    if exists:
        yield desired,True,(old^desired).bit_count()


def optimize(tensor, scratch_budget):
    """Minimize CX for fixed term order and at most one clean cache per operand.

    Search masks over all terms, configurations (A), (B), (A,B), or neither.
    Because each template has exactly one CCX per term, this also minimizes total
    gates among this grammar at the allotted budget, not across all circuits.
    """
    if type(scratch_budget) is not int or not 0 <= scratch_budget <= 2:
        raise ValueError('only 0-2 cache slots supported')
    n=_degree(tensor); best=None; best_plan=None
    for a_enabled,b_enabled in [(False,False),(True,False),(False,True),(True,True)]:
        if a_enabled+b_enabled>scratch_budget: continue
        dp={(0,0):(0,())}
        for a,b,w in tensor.terms:
            nd={}
            output_price=2*(w.bit_count()-1)
            for (ap,bp),(cost,path) in dp.items():
                for an,ac,acost in _choices(ap,a,a_enabled):
                    for bn,bc,bcost in _choices(bp,b,b_enabled):
                        key=(an,bn); candidate=(cost+acost+bcost+output_price,path+((ac,bc),))
                        if key not in nd or candidate<nd[key]: nd[key]=candidate
            dp=nd
        cost,path,final=min((price+a.bit_count()+b.bit_count(),p,(a,b)) for (a,b),(price,p) in dp.items())
        score=(cost,a_enabled+b_enabled,path)
        if best is None or score<best:
            best=score;best_plan=(a_enabled,b_enabled,path,final)
    a_enabled,b_enabled,path,final=best_plan
    gates=[]; ca=3*n if a_enabled else None; cb=3*n+int(a_enabled) if b_enabled else None
    masks=[0,0]
    for (a,b,w),(use_a,use_b) in zip(tensor.terms,path):
        restores=[];controls=[]
        for i,(mask,use,cache,base) in enumerate(((a,use_a,ca,0),(b,use_b,cb,n))):
            if use:
                gates.extend(('CX',bit,cache) for bit in _bits(masks[i]^mask,base)); masks[i]=mask; controls.append(cache)
            else:
                pivot,*other=_bits(mask,base); seq=[('CX',bit,pivot) for bit in other]; gates.extend(seq); restores.extend(seq); controls.append(pivot)
        pivot,*other=_bits(w,2*n); seq=[('CX',pivot,bit) for bit in other]; gates.extend(seq)
        gates.append(('CCX',*controls,pivot)); gates.extend(reversed(seq)); gates.extend(reversed(restores))
    for mask,cache,base in ((masks[0],ca,0),(masks[1],cb,n)):
        gates.extend(('CX',bit,cache) for bit in _bits(mask,base))
    width=3*n+a_enabled+b_enabled
    c=Circuit(tuple(range(width)),tuple(range(3*n,width)),tuple(gates))
    assert sum(g[0]=='CX' for g in c.gates)==best[0]
    return c,{'status':'OPTIMAL_IN_FIXED_ORDER_CACHE_GRAMMAR','budget':scratch_budget,'cache_plan':path,'resources':resources(c)}


def certify(tensor,circuit):
    """Independent exact ANF propagation, including arbitrary targets and ancillas."""
    n=_degree(tensor); size=3*n
    if circuit.logical!=tuple(range(size)) or circuit.wires!=tuple(range(len(circuit.wires))):
        raise ValueError('wrong layout')
    state=[{1<<i} if i<size else set() for i in circuit.wires]
    for op,*q in circuit.gates:
        if op=='CX': state[q[1]] ^= state[q[0]]
        elif op=='CCX':
            out=set()
            for a in state[q[0]]:
                for b in state[q[1]]:
                    m=a|b
                    if m.bit_count()>2: raise ValueError('degree exceeds certificate domain')
                    if m in out: out.remove(m)
                    else: out.add(m)
            state[q[2]] ^= out
        else: raise ValueError('unsupported gate')
    want=[{1<<i} if i<size else set() for i in circuit.wires]
    for i in range(n):
        for j in range(n):
            w=_basis_product(tensor,i,j)
            for k in range(n):
                if w>>k&1: want[2*n+k].add((1<<i)|(1<<(n+j)))
    if state!=want: raise ValueError('failed arbitrary-target or restoration certificate')
    return {'status':'EXACT_ANF','basis_products':n*n,'phase_zero':True,'arbitrary_target':True,'clean_restored':True,'circuit_id':circuit.id}


def import_ff_payload(payload):
    """Import cross-repo FF schema; independently check maps, tensor and circuit.

    Source hash binds serialized tensor only; it is not proof of raw DQI bytes.
    """
    import hashlib,json
    from .ff import Field
    if payload.get('schema')!='axiom.ff.mul-xor/v1': raise ValueError('unsupported FF payload')
    f=payload['field']; n=f['degree']; field=Field(n,f['polynomial'])
    def linear(maps,val):
        x=0
        for i,col in enumerate(maps):
            if val>>i&1: x^=field.check(col)
        return x
    maps=[f[k] for k in ('left_to_poly','right_to_poly','poly_to_out')]
    for m in maps:
        if len(m)!=n: raise ValueError('wrong basis map width')
        # Gaussian elimination over F2; singular maps must not pass even if a
        # contrived tensor matches their products.
        basis={}
        for col in m:
            x=field.check(col)
            while x and x.bit_length() in basis: x^=basis[x.bit_length()]
            if not x: raise ValueError('singular coordinate map')
            basis[x.bit_length()]=x
    matrix=payload['source_tensor']; expected=tuple(tuple(linear(maps[2],field.mul(maps[0][i],maps[1][j])) for j in range(n)) for i in range(n))
    if any(type(x) is not int for row in matrix for x in row) or tuple(map(tuple,matrix))!=expected: raise ValueError('basis mapping mismatch')
    if hashlib.sha256(json.dumps(matrix,separators=(',',':')).encode()).hexdigest()!=payload['source_tensor_sha256']:
        raise ValueError('source tensor hash mismatch')
    t=CoordinateBilinear(n,expected,tuple(map(tuple,payload['terms'])))
    layout = payload.get("interface")
    if not isinstance(layout, dict):
        raise ValueError("missing FF interface")
    count = layout.get("scratch")
    expected_layout = dict(inputs=["left", "right", "target"],
                           outputs=["left", "right", "target XOR product"],
                           bank_width=n, scratch=count, target_initial_state="arbitrary")
    if (type(count) is not int or not 0 <= count <= 128
            or type(layout.get("bank_width")) is not int or layout != expected_layout):
        raise ValueError("invalid FF interface")
    c=Circuit(tuple(range(3*n+count)),tuple(range(3*n,3*n+count)),tuple(map(tuple,payload['gates'])))
    proof=certify(t,c)
    claimed=payload.get('resources')
    if not isinstance(claimed,dict) or any(type(claimed.get(k)) is not int for k in ('width','scratch','cx','ccx','cz')):
        raise ValueError("invalid FF resource type")
    if (claimed['width'],claimed['scratch'],claimed['cx'],claimed['ccx'],claimed['cz'])!=(len(c.wires),count,sum(g[0]=='CX' for g in c.gates),sum(g[0]=='CCX' for g in c.gates),0):
        raise ValueError('resource mismatch')
    return t,c,proof


def select_sequential(regions, *, registered_width, scratch_cap):
    """Exact separable global choice for disjoint sequential certified blocks.

    Each region = (ambient_scratch, tensor, ((label, circuit), ...)). Scratch
    is reusable *between* regions because each candidate restores it. Selection
    minimizes total CCX first, total gates second at the joint width cap.
    Ambient occupancy is a trusted caller input, not automatically a proof of
    external lifetimes. Overlapping regions require a different allocator.
    """
    if any(type(x) is not int or x<0 for x in (registered_width,scratch_cap)):
        raise ValueError('bad resource caps')
    rows=[]; peak=0
    for ambient,t,alternatives in regions:
        if type(ambient) is not int or ambient<0 or registered_width<3*_degree(t): raise ValueError('bad region occupancy')
        candidates=[]
        for label,c in alternatives:
            proof=certify(t,c); r=resources(c); need=ambient+len(c.clean)
            if need<=scratch_cap: candidates.append((r['toffoli'],r['gates'],need,label,c,proof))
        if not candidates: return {'status':'INFEASIBLE_IN_CANDIDATE_SET','region':len(rows),'scratch_cap':scratch_cap}
        ccx,gates,need,label,c,proof=min(candidates,key=lambda x:x[:4]); peak=max(peak,need)
        rows.append({'selected':label,'scratch_peak':need,'gates':gates,'ccx':ccx,'certificate':proof})
    return {'scope':'HYPOTHETICAL_OCCUPANCY_ONLY','global_width_verified':False,'status':'OPTIMAL_IN_SEQUENTIAL_CANDIDATE_SET','regions':rows,'scratch_peak':peak,'width':registered_width+peak,'gates':sum(r['gates'] for r in rows),'ccx':sum(r['ccx'] for r in rows)}
