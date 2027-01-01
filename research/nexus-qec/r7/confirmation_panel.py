"""Fixed follow-up panel. Never participates in proposal or promotion."""
import json
from pathlib import Path
import sys
from scipy.stats import beta
from flows import verify_live
from logical import circuit, require, run, SWAP_ROUTE

SHOTS = 131072
SEED = 202612318251


def panel(receipt):
    require(receipt["state"] == "admitted" and not receipt["refused_jobs"], "no winner")
    winner = receipt["incumbent_config"]["word"]
    require(winner != SWAP_ROUTE and receipt["incumbent_config"]["native"], "wrong design")
    require(not any(j["seed"] in (SEED, SEED+1) for j in receipt["jobs"]), "reused panel")
    rows = []
    for word in (SWAP_ROUTE, winner):
        for native in (False, True):
            for i,b in enumerate("xz"):
                verify_live(circuit(word,b,native))
                row = run(word,b,native,SHOTS,SEED+i)
                k = row["fails"]
                interval = [float(beta.ppf(.025,k,SHOTS-k+1)) if k else 0,
                            float(beta.ppf(.975,k+1,SHOTS-k)) if k<SHOTS else 1]
                rows.append(dict(word=word,native=native,basis=b,seed=SEED+i,
                                 marginal_interval95=interval,**row))
    return rows


if __name__ == "__main__":
    print(json.dumps(panel(json.loads(Path(sys.argv[1]).read_text())), indent=2))
