"""Write the frozen holdout schedule only; no proposer/checker imports or calls."""
from pathlib import Path
import json
from discovery import _truth_model, _field_panel, _digest
P=Path(__file__).parent
records={}
for unit in range(69,83):
    n=24 if unit==71 else (2 if unit==81 else 12)
    truth,_=_truth_model(n,1 if unit==70 else 0)
    panel=_field_panel(truth,n,unit)
    records[str(unit)]={"panel":panel,"commitment":_digest(panel)}
for unit in (83,84):
    c=4 if unit==84 else 3
    row=lambda x:[x,x*x+2*x+c]
    panel={"adjudication":[row(x)for x in (9,10,11)],
           "forward":[row(x)for x in (12,13,14)],
           "replication":[row(x)for x in (15,16,17)]}
    records[str(unit)]={"panel":panel,"commitment":_digest(panel)}
P.joinpath("holdout-panels.json").write_text(json.dumps(records,sort_keys=True,indent=2)+"\n")
print("Frozen 16 panels; no candidate generation occurred")
