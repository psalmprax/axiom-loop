"""Separate compact-template ordering. Never mix typed proof outcomes with literal training."""
from fractions import Fraction
from selector import digest

def train_typed(histories):
    stats={}
    for d,events,policy in histories:
        current=d
        for e in events:
            key=(current["family"],current["variant"],current["width"],policy,e["pass"])
            z=stats.setdefault(key,{"trials":0,"admits":0})
            z["trials"]+=1;z["admits"]+=int(e["result"]["decision"]=="admit")
            if e["result"]["decision"]=="admit":current=e["result"]["candidate"]
    return {"version":"qos.typed-selector.v1","stats":[{"key":list(k),**v}for k,v in sorted(stats.items())],
            "scope":"typed structured historical transition prior only; no new native samples or literal pass labels"}

def order_typed(descriptor,eligible,model,policy,transitions):
    rows=list(eligible)
    if len(rows)!=len(set(rows))or any(x not in transitions for x in rows):raise ValueError("invalid typed eligible pass list")
    stats={tuple(x["key"]):x for x in model["stats"]}
    ranked=[]
    for i,name in enumerate(rows):
        family,variant,_=transitions[name]
        # Applicability is an advisory descriptor match. Do not suppress
        # any registered eligible pass, including unknown history.
        applicable=int((family,variant)==(descriptor["family"],descriptor["variant"]))
        z=stats.get((descriptor["family"],descriptor["variant"],descriptor["width"],policy,name),{})
        score=Fraction(z.get("admits",0)+1,z.get("trials",0)+2)
        ranked.append((applicable,score,i,name))
    ranked.sort(key=lambda t:(-t[0],-t[1],t[2]))
    return [t[3]for t in ranked]
