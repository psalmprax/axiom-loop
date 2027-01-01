from analyze import parse,calc,terms
import itertools,json,collections,time
def canonical(ph):
    piv={}
    def coord(x):
        c=0
        while x:
            k=x.bit_length()-1
            if k not in piv:
                new=1<<len(piv);piv[k]=(x,c^new)
                return new # new basis element is the complete original input vector
            a,b=piv[k];x^=a;c^=b
        return c
    # correct: stored residual x has coordinate c^new; original coordinate new
    return tuple(tuple(coord(v) for v in g[4])for g in ph)
def rank(rows):
    piv={}
    for x in rows:
        while x:
            k=x.bit_length()-1
            if k in piv:x^=piv[k]
            else:piv[k]=x;break
    return len(piv)
def cubics(forms):
    return terms(forms,3)
def supports(cubic):
    cols=collections.defaultdict(int)
    for a,b,c in cubic:
        cols[(a,b)]^=1<<c;cols[(a,c)]^=1<<b;cols[(b,c)]^=1<<a
    return rank(cols.values())
def main():
 d=collections.defaultdict(list)
 for h,w in parse('best/phase/windows.txt'):
    d[canonical(calc(h,w))].append(h)
 print('unique',len(d),'sizes',[(len(k),len(v))for k,v in d.items()],flush=True)
 result=[]
 for forms,blocks in d.items():
    polys=[cubics(f) for f in forms]
    stats={};wins=[]
    for n in [2,3,4]:
        counts=collections.Counter()
        for subset in itertools.combinations(range(len(forms)),n):
            p=set()
            for i in subset:p^=polys[i]
            r=supports(p);counts[r]+=1
            if r<=3*(n-1):wins.append([list(subset),r])
        stats[n]=dict(counts)
        print('size',len(forms),'blocks',len(blocks),'subset',n,'rank',counts,'possible',sum(v for k,v in counts.items() if k<=3*(n-1)),flush=True)
    result.append(dict(forms=forms,blocks=blocks,stats=stats,possible=wins))
 json.dump(result,open('best/phase/subsets.json','w'),indent=2)
if __name__=='__main__':main()
