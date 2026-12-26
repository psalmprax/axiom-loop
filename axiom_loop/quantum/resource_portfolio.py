"""Opt-in local circuit portfolio accounting; never a competition admission gate."""
from collections import Counter

ARITY = {'NEG':0,'Z':1,'X':1,'CZ':2,'CX':2,'SWAP':2,'CCZ':3,'CCX':3,
         'CSWAP':3,'HMR':1,'BIT_STORE0':0,'BIT_STORE1':0,'BIT_INVERT':0,
         'PUSH_CONDITION':0,'POP_CONDITION':0}
TOFFOLI_LIKE = ('CCX','CCZ','CSWAP')

def _counts(gates, width):
    counts = Counter()
    depth = 0
    for op, q, bit, guard in gates:
        if op not in ARITY or len(q)!=ARITY[op] or len(set(q))!=len(q):
            raise ValueError('unsupported or malformed gate')
        if any(type(x) is not int or not 0<=x<width for x in q):
            raise ValueError('invalid coordinate')
        if (bit is not None)!=(op=='HMR' or op.startswith('BIT_')):
            raise ValueError('invalid destination')
        if any(x is not None and (type(x) is not int or x<0) for x in (bit,guard)):
            raise ValueError('invalid classical coordinate')
        if op=='PUSH_CONDITION':
            if guard is None: raise ValueError('missing guard')
            depth+=1
        elif op=='POP_CONDITION':
            if guard is not None or not depth: raise ValueError('unbalanced guard')
            depth-=1
        counts[op]+=1
    if depth: raise ValueError('unbalanced guard')
    return counts

def _cost(counts):
    return {'operations':sum(counts.values()),'toffoli_like':sum(counts[k] for k in TOFFOLI_LIKE),
            'by_opcode':dict(sorted(counts.items()))}

def evaluate_local_portfolio(n, rows, source, routes):
    """Run caller-provided compiler/checker pairs; select only verified local candidates.

    Checkers are trusted callbacks supplied by the caller, not proof by this
    function. All counted instructions are static (conditional or not).
    Input/output adapters are explicitly included; the original interface's
    width is retained. No full-circuit liveness, timing, or score is inferred.
    """
    if type(n) is not int or n<1: raise ValueError('invalid original width')
    rows=tuple(rows);source=tuple(source)
    base=_cost(_counts(source,n))
    candidates=[]; rejected=[]
    for name,(compile_,verify) in sorted(routes.items()):
        try:
            candidate=compile_(n,rows,source)
            result=verify(n,rows,source,candidate)
            if result.get('verified') is not True:
                raise ValueError('unverified candidate')
            w=candidate['width']
            if type(w) is not int or not 0<w<=n:raise ValueError('invalid reduced width')
            encode=_counts(candidate['encode'],n)
            core=_counts(candidate['operations'],w)
            decode=_counts(candidate['decode'],n)
            total=_cost(encode+core+decode)
        except (ValueError,AssertionError,KeyError,IndexError,TypeError) as error:
            rejected.append({'route':name,'reason':type(error).__name__+': '+str(error)})
            continue
        row={'route':name,'local_width':w,'interface_width':n,
             'encode':_cost(encode),'core':_cost(core),'decode':_cost(decode),
             'total':total,
             'noninferior_static_cost':total['operations']<=base['operations'] and total['toffoli_like']<=base['toffoli_like']}
        candidates.append(row)
    eligible=[r for r in candidates if r['noninferior_static_cost'] and
              (r['local_width']<n or r['total']['operations']<base['operations'] or r['total']['toffoli_like']<base['toffoli_like'])]
    best=min(eligible,key=lambda r:(r['local_width'],r['total']['toffoli_like'],r['total']['operations'],r['route']),default=None)
    return {'status':'LOCAL_PORTFOLIO_ONLY','source':base,'interface_width':n,
            'selected':best['route'] if best else 'source','candidates':candidates,
            'rejected':rejected,'full_circuit_verified':False,
            'competition_promotion':False}
