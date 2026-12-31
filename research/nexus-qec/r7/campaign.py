"""Use the R6 checks and transaction protocol, with path-independent tie breaks."""
import sys
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"qos-nexus-qec-r6/optimizer"))
import engine


class Campaign(engine.Engine):
    def choose(self, inc, proposals, roundno):
        _, frontier = super().choose(inc, proposals, roundno)
        baseline = self.resultset(inc)
        winners = [key for key in frontier if engine.compare(self.resultset(key), baseline)[0]]

        def priority(key):
            rows = self.resultset(key)
            return (sum(r["empirical_error"]["fails"] for r in rows),
                    engine.canonical(self.config(key)))

        return min(winners, key=priority, default=inc), frontier


def main(work):
    campaign = Campaign(HERE/"adapter.py", work)
    try:
        receipt = campaign.run(max_jobs=12, max_rounds=3)
        print(json.dumps({k:receipt[k] for k in ("state","checkpoint_sha256","incumbent_config")}))
        if receipt["state"] not in ("admitted","rollback_or_unchanged") or receipt["refused_jobs"]:
            raise RuntimeError("unverified campaign")
    finally:
        campaign.close()


if __name__ == "__main__":
    main(sys.argv[1])
