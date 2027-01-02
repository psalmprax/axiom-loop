import json,sys
TIMING={"elapsed","setup_s","dense_s","compressed_s","factor_s","elapsed_ratio","end_to_end_ratio","compressed_vs_factor"}
def strip(x):
    if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k not in TIMING}
    if isinstance(x,list):return [strip(v) for v in x]
    return x
for a,b in zip(sys.argv[1::2],sys.argv[2::2],strict=True):
    assert strip(json.load(open(a)))==strip(json.load(open(b))),(a,b)
print("All deterministic evidence reproduced; timings excluded")
