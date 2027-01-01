"""Summarize a receipt after R6 engine validation. No independent trust in JSON."""
import json
from pathlib import Path
import sys


def summarize(run):
    if (run["state"] not in ("admitted","rollback_or_unchanged") or run["refused_jobs"]
            or not run["passed"] or run["finalization"][0]["status"] != "complete"):
        raise ValueError("incomplete or refused campaign")
    jobs = []
    for job in run["jobs"]:
        if job["state"] != "complete":
            raise ValueError("unfinished job")
        result = json.loads(job["result"])
        jobs.append(dict(config=result["config"], seed=job["seed"],
                         holdout=job["seed"] in run["fresh_panel_seeds"],
                         errors=result["strata"], resources=result["resources"],
                         audits={b:{k:v for k,v in row.items()
                                    if k not in ("shots","fails","resources")}
                                 for b,row in result["rows"].items()}))
    return dict(state=run["state"], winner=run["incumbent_config"],
                checkpoint=run["checkpoint_sha256"], identity=run["identity"],
                evaluations=run["actual_completed_evaluations"], candidates=run["unique_candidates"],
                jobs=jobs)


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_text())), indent=2))
