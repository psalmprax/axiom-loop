#!/bin/bash
# Run from the workspace parent containing best/phase with authorized source at source.kmb.
set -euo pipefail
D=best/phase
echo 'b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09  best/phase/source.kmb' | sha256sum -c
for n in window phase_transport hmr_sink hmr_linear hmr_dual hmr_nonlinear subset5 subset6 five12 six_signature; do g++ -O3 -std=c++17 "$D/$n.cpp" -o "$D/$n"; done
"$D/window" "$D/source.kmb" "$D/windows.txt" >"$D/windows.log"
python "$D/analyze.py"
python "$D/subsets.py" >"$D/subsets.log"
python "$D/triples.py" >"$D/triples.log"
python "$D/quads.py" >"$D/quads.log"
python - <<'PY'
import json
for i,x in enumerate(json.load(open('best/phase/subsets.json'))):
 with open(f'best/phase/chart{i}.txt','w') as f:
  print(len(x['forms']),max(q.bit_length()for r in x['forms']for q in r),file=f)
  for r in x['forms']:print(*r,file=f)
PY
for i in 0 1; do
 "$D/subset5" "$D/chart$i.txt" "$D/fives$i.txt" >"$D/fives$i.log"
 "$D/five12" "$D/chart$i.txt" "$D/fives$i.txt" >"$D/five12-$i.log"
 "$D/subset6" "$D/chart$i.txt" "$D/sixes$i.txt" >"$D/sixes$i.log"
done
python "$D/five_all_verify.py" >"$D/five-independent.log"
python - <<'PY'
import sys,json,collections;sys.path.insert(0,'best/phase');from subsets import canonical
with open('best/phase/sixes-unique.txt','w') as f:
 for i,x in enumerate(json.load(open('best/phase/subsets.json'))):
  d=collections.defaultdict(collections.Counter)
  for line in open(f'best/phase/sixes{i}.txt'):
   *t,r=map(int,line.split());forms=[x['forms'][j]for j in t]; d[r][canonical([(0,0,0,0,forms[j])for j in range(len(t))])]+=1
  for r,v in d.items():
   for forms,n in v.items():print(i,r,n,max(q.bit_length()for j in forms for q in j),*(q for j in forms for q in j),file=f)
PY
"$D/six_signature" "$D/sixes-unique.txt" >"$D/sixes-signature.log"
for n in 9 12 13; do python "$D/six$n.py" >"$D/six$n.log";done
"$D/phase_transport" "$D/source.kmb" "$D/transport.txt" >"$D/transport.log"
for n in sink linear dual nonlinear; do "$D/hmr_$n" "$D/source.kmb" "$D/hmr-$n.txt" >"$D/hmr-$n.log";done
(cd "$D"; python phase_math_tests.py >tests.log 2>&1)
