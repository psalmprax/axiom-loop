"""Frobenius-chart controlled form sharing across a rank-one tensor.
Each group is represented by a low-dimensional F2 subspace. The
selector is multiplied into its basis exactly once per basis coordinate.
"""
def cover_forms(forms, capacity):
    remaining=set(forms)-{0}
    out=[]
    while remaining:
        # span element -> coordinates relative to the selected basis
        span={0:0};basis=[]
        while len(basis)<capacity:
            if remaining <= span.keys():break
            candidates=remaining-span.keys()
            # Maximize exact closure of actual requested forms.
            chosen=max(candidates,key=lambda x:(sum((y^x) in remaining for y in span),-x.bit_count(),-x))
            bit=1<<len(basis);basis.append(chosen)
            span.update({y^chosen:c|bit for y,c in tuple(span.items())})
        assigned={x:span[x] for x in sorted(remaining&span.keys())}
        assert assigned
        for x,m in assigned.items():
            got=0
            for i,b in enumerate(basis):
                if m>>i&1:got^=b
            assert got==x
        out.append((tuple(basis),assigned));remaining-=assigned.keys()
    return out
