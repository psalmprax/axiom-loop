"""Cross-runner latency prediction with a fixed maximum absolute error budget.

Only the target's available method names and shapes enter prediction. Time
and error of the nominated method are revealed afterwards, with no retry.
"""
import math
from statistics import median
import numpy as np

BASE = "torch_fp32"
LIMIT = .03


def _features(shape):
    m, n, k = shape
    x, y = math.log2(m)/5, math.log2(n*k/65536)/4
    return [1., x, y, x*y, x*x, y*y]


def index(job):
    rows = {}
    flags = set()
    for r in job["records"]:
        key = tuple(r["shape"])
        if (len(key)!=3 or any(type(v) is not int or v<1 for v in key)
                or key in rows or type(r["amx_available"]) is not bool
                or BASE not in r["median_ns"] or set(r["errors"])!=set(r["median_ns"])):
            raise ValueError("invalid or duplicate workload")
        for arm,t in r["median_ns"].items():
            e = r["errors"][arm]["max_abs"]
            if (type(t) is not int or t<1 or type(e) not in (int,float) or
                    not math.isfinite(e) or e<0):
                raise ValueError("invalid measurement")
        flags.add(r["amx_available"])
        rows[key] = r
    if len(flags)!=1:
        raise ValueError("inconsistent backend capabilities")
    return flags.pop(), rows


def nominate(sources, shape, available):
    """Fit regularized cost surfaces per method on the opposite AMX group."""
    candidates = sorted(set(available).intersection(*(set(r["median_ns"]) for src in sources
                                                        for r in src.values())))
    safe, exact, global_cost, model = [], {}, {}, {}
    for arm in candidates:
        samples, x, y = [], [], []
        for src in sources:
            for dims,r in src.items():
                cost = math.log(r["median_ns"][arm]/r["median_ns"][BASE])
                x.append(_features(dims))
                y.append(cost)
                if dims == shape:
                    samples.append(cost)
        if max(src[shape]["errors"][arm]["max_abs"] for src in sources) <= LIMIT:
            safe.append(arm)
        exact[arm] = median(samples)
        global_cost[arm] = median(y)
        X = np.asarray(x)
        coeff = np.linalg.solve(X.T@X+.05*np.eye(X.shape[1]), X.T@np.asarray(y))
        model[arm] = float(np.asarray(_features(shape)) @ coeff)
    fixed = [arm for arm in candidates if all(r["errors"][arm]["max_abs"]<=LIMIT
                                              for src in sources for r in src.values())]
    if not safe or not fixed:
        raise ValueError("no numerically eligible alternative")
    return {"learned": min(safe,key=model.get),
            "lookup": min(safe,key=exact.get),
            "global": min(fixed,key=global_cost.get)}


def evaluate(jobs):
    if (len(jobs)<2 or len({j["worker"] for j in jobs})!=len(jobs)
            or len({j["job"] for j in jobs})!=len(jobs)
            or len({j["benchmark"] for j in jobs})!=1):
        raise ValueError("require distinct workers and matching benchmark source")
    data = [index(j) for j in jobs]
    if len({frozenset(r) for _,r in data})!=1 or len({f for f,_ in data})!=2:
        raise ValueError("need matching shapes and both AMX capability groups")
    out = []
    for job,(flag, target) in zip(jobs,data):
        train = [r for f,r in data if f!=flag]
        rows = []
        for shape,r in sorted(target.items()):
            picks = nominate(train, shape, list(r["median_ns"]))
            timings = {k:r["median_ns"][v] for k,v in picks.items()}
            errors = {k:r["errors"][v]["max_abs"] for k,v in picks.items()}
            rows.append(dict(shape=list(shape), picks=picks, ns=timings, errors=errors))
        ok = all(v<=LIMIT for r in rows for v in r["errors"].values())
        ratios = {arm:sum(r["ns"][arm] for r in rows)/sum(r["ns"]["learned"] for r in rows)
                  for arm in ("global","lookup")}
        out.append(dict(job=job["job"], amx=flag, source=[j["job"] for j,(f,_) in zip(jobs,data)
                    if f!=flag], rows=rows, quality=ok, ratios=ratios))
    return dict(targets=out, consistent=all(r["quality"] and min(r["ratios"].values())>=1.03
                                          for r in out))


def guard_target(proposed, observed_errors):
    """Use paired reference outputs on the target before accepting a recommendation.

    Run separately on the deployment fixture. The dense reference is the
    only fallback, and only if its zero error is present.
    """
    if type(proposed) is not str or proposed not in observed_errors or BASE not in observed_errors:
        raise ValueError("unverified target method")
    for v in observed_errors.values():
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:
            raise ValueError("invalid target error")
    if observed_errors[BASE] != 0:
        raise ValueError("reference mismatch")
    return proposed if observed_errors[proposed] <= LIMIT else BASE


def replay_guard(jobs, transfer):
    """Count offline target vetoes. This gives no new out-of-sample latency evidence."""
    if transfer != evaluate(jobs):
        raise ValueError("transfer record changed")
    result = []
    for job,record in zip(jobs, transfer["targets"]):
        _,data = index(job)
        for row in record["rows"]:
            choice = row["picks"]["learned"]
            observations = data[tuple(row["shape"])]["errors"]
            approved = guard_target(choice,{k:v["max_abs"] for k,v in observations.items()})
            if approved != choice:
                result.append(dict(job=job["job"],shape=row["shape"],vetoed=choice,
                                   observed=observations[choice]["max_abs"],fallback=approved))
    return result


def calibrated_transfer(jobs):
    """Three matched target calibration shapes; hold the remaining nine out.

    The same full calibration rows are supplied to both corrected lookup and
    corrected learned methods. Source error guards are augmented with the
    target's observed errors on calibration. Report accuracy and latency on
    the held-out rows without using their values in selection.
    """
    evaluated=evaluate(jobs)
    indexed=[index(j) for j in jobs]
    targets=[]
    for job,(flag,target) in zip(jobs,indexed):
        sources=[r for f,r in indexed if f!=flag]
        # Fixed before examining a target's timing. One shape per width.
        calib=[(m,n,k) for m,n,k in sorted(target) if m==4]
        if len(calib)!=3 or len(target)!=12:
            raise ValueError("calibration protocol expects twelve shapes")
        candidates=sorted(set.intersection(*(set(r["median_ns"]) for src in sources
                                               for r in src.values()),
                                            *(set(target[s]["median_ns"]) for s in calib)))
        corrections, models, exact={}, {}, {}
        # Correct relative latency by a global robust median OR a width-
        # dependent ridge model. Neither uses held-out target timings.
        for arm in candidates:
            exact[arm]={shape:median(math.log(r[shape]["median_ns"][arm]/
                                     r[shape]["median_ns"][BASE]) for r in sources)
                        for shape in target}
            residual=np.array([math.log(target[s]["median_ns"][arm]/target[s]["median_ns"][BASE])
                               -exact[arm][s] for s in calib])
            x=np.array([[1.,_features(s)[2]] for s in calib])
            corrections[arm]=float(np.median(residual))
            models[arm]=np.linalg.solve(x.T@x+.1*np.eye(2),x.T@residual)
        rows=[]
        for shape,r in sorted(target.items()):
            if shape in calib:
                continue
            safe=[arm for arm in candidates if arm in r["median_ns"] and
                  max(s[shape]["errors"][arm]["max_abs"] for s in sources)<=LIMIT and
                  max(target[s]["errors"][arm]["max_abs"] for s in calib)<=LIMIT]
            if BASE not in safe:
                raise ValueError("no safe reference")
            picks=dict(
                corrected_lookup=min(safe,key=lambda a:exact[a][shape]+corrections[a]),
                corrected_model=min(safe,key=lambda a:exact[a][shape]+
                                    float(np.array([1.,_features(shape)[2]])@models[a])))
            for a in picks.values():
                if a not in r["median_ns"]:
                    raise ValueError("unsupported route")
            timings={k:r["median_ns"][a] for k,a in picks.items()}
            errors={k:r["errors"][a]["max_abs"] for k,a in picks.items()}
            rows.append(dict(shape=list(shape),picks=picks,ns=timings,errors=errors))
        score=sum(r["ns"]["corrected_lookup"] for r in rows)/sum(r["ns"]["corrected_model"] for r in rows)
        quality=all(v<=LIMIT for r in rows for v in r["errors"].values())
        targets.append(dict(job=job["job"],calibration=calib,rows=rows,ratio=score,quality=quality))
    return dict(targets=targets,consistent=all(t["quality"] and t["ratio"]>=1.03 for t in targets),
                source_only_consistent=evaluated["consistent"])
