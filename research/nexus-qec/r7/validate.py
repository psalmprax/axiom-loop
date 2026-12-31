"""Reproduce the deterministic R7 measurements and reject mismatched results."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from logical import require

HERE=Path(__file__).resolve().parent
E=HERE/"evidence"


def read(name):
    return json.loads((E/(name+".json")).read_text())


def strip_times(value):
    if isinstance(value,list):
        return [strip_times(x) for x in value]
    if isinstance(value,dict):
        return {k:strip_times(v) for k,v in value.items()
                if not k.endswith("cpu_ns") and k not in ("qpy_sha256","identity","checkpoint")}
    return value


def compare(name,observed):
    actual=strip_times(observed)
    expected=strip_times(read(name))
    if name=="campaign":
        # Job IDs contain the environment-specific source path. Match the
        # complete records by semantic config and seed, not job-ID order.
        for value in (actual,expected):
            value["jobs"].sort(key=lambda row:(json.dumps(row["config"],sort_keys=True),row["seed"]))
    require(actual==expected,"replay mismatch: "+name)


def core(receipt):
    from report import summarize
    from confirmation_panel import panel
    from execution import crosscheck
    from compare import benchmark
    from active import run
    from routing import check_line
    from risk import audit
    from universal import audit as universal_audit
    from risk_union import union
    result=json.loads(Path(receipt).read_text())
    compare("campaign",summarize(result))
    compare("confirmation",panel(result))
    compare("compilers",benchmark())
    compare("aer",crosscheck())
    compare("placement",check_line())
    # Aer bitstring order is not a proof invariant; sample hash depends on
    # run-time dictionary ordering. Explicitly compare error counts and design.
    active=run()
    require(active["total_cases"]==680 and active["total_shots"]==5440 and
            active["errors"]==active["syndrome_errors"]==0 and
            active["disabled_feedback_negative_errors"]==32,"dynamic experiment")
    compare("risk",audit(E))
    compare("universal",universal_audit())
    # High-distance jobs independently regenerate complete physical graphs;
    # normal CI replays artifact arithmetic, not the expensive graph search.
    high=union([E/"high-distance-x.json",E/"high-distance-z.json"])
    require(high["distance"]==101 and high["physical_per_memory"]==20401
            and high["target_met"] is True,"high-distance scope or threshold")
    compare("high-distance-union",high)
    print("R7 core evidence replay passed")


def external(ibm,nvidia):
    from bb_discovery import scan,verify_ibm
    from industry import microsoft,panel_decoder
    from decoder_upgrade import run
    from cudaq_compare import run as cudaq_run
    rows=[scan(l,m,w,cap=6) for l,m in ((3,4),(4,4),(3,5),(3,6)) for w in ((2,3),(3,3))]
    compare("bb",dict(panels=rows,independent=verify_ibm(rows,ibm)))
    compare("industry",dict(microsoft=microsoft(),decoder=panel_decoder(nvidia)))
    compare("cudaq-logical",cudaq_run())
    actual=run()
    # Timing-based Pareto decisions are host-specific. Accuracy and validity
    # must reproduce exactly; never freeze a speed claim across machines.
    expected=read("decoder-upgrade")
    require(actual["accuracy_candidate"]==expected["accuracy_candidate"],"accuracy gate")
    require(strip_times(actual["rows"])==strip_times(expected["rows"]),"decoder replay")
    print("R7 independent IBM/Microsoft/NVIDIA-interface and CPU decoding evidence replay passed")


def check_manifest():
    manifest=json.loads((HERE/"manifest.json").read_text())
    for name,digest in manifest.items():
        p=HERE/name
        require(p.resolve().is_relative_to(HERE) and p.is_file() and
                hashlib.sha256(p.read_bytes()).hexdigest()==digest,"source or evidence changed: "+name)
    print(f"{len(manifest)} source and evidence identities verified")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--receipt")
    p.add_argument("--ibm-source")
    p.add_argument("--nvidia-source")
    args=p.parse_args()
    check_manifest()
    if args.receipt:
        core(args.receipt)
    if args.ibm_source:
        require(args.nvidia_source,"NVIDIA source required")
        external(args.ibm_source,args.nvidia_source)
