"""Reproduce the deterministic recorded summaries/rows; timing is nonsemantic."""
import json,sys
def strip(v):
    if isinstance(v,dict):return {k:strip(x) for k,x in v.items() if k!="elapsed"}
    if isinstance(v,list):return [strip(x) for x in v]
    return v
if __name__=="__main__":
    for a,b in zip(sys.argv[1::2],sys.argv[2::2],strict=True):
        assert strip(json.load(open(a)))==strip(json.load(open(b))), (a,b)
    print("Deterministic evidence reproduced")
