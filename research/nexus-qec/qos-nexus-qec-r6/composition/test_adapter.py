import json
from pathlib import Path
from adapter import baseline_config,generate,evaluate,verify
D=Path(__file__).parent
rows=[]
for name,config in [('baseline',baseline_config()),('relaxed',generate(0,baseline_config())[0])]:
 p=D/name;r=evaluate(config,0,p);assert verify(config,0,r,p)
 bad=json.loads(json.dumps(r));bad['risk_upper']='0';assert not verify(config,0,bad,p)
 bad=json.loads(json.dumps(r));bad['resources']['inner_blocks']-=1;assert not verify(config,0,bad,p)
 rows.append(dict(config=config,result=r,verified=True,risk_mutation_refused=True,resource_mutation_refused=True))
(D/'adapter-tests.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Both exact profiles verified and risk/resource mutations refused')
