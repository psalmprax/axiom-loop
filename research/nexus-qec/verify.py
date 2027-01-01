"""Verify the frozen R6 evidence and optionally run isolated tests or cross-check sibling repos."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

ROOT = Path(__file__).resolve().parent
R6 = ROOT / "qos-nexus-qec-r6"
FLEET = "78b71db0ef4fac06b35203a6fd0aeb8f802ff3ea3c85c5c4a2791a56162d15b7"
SUMMARY = "c6df820ff360119676e8612cbf26b3039ec538441cb131d14a1d700960ec826b"
TRACKS = {"geometry", "decoder", "certificate", "certificate-frontier", "joint",
          "composition", "extraction"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def evidence():
    sources = read(ROOT / "sources.json")
    for name, digest in sources.items():
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and sha(path) == digest, name)
    folder = R6 / "optimizer"
    require(sha(folder / "fleet-receipt.json") == FLEET, "fleet identity")
    fleet = read(folder / "fleet-receipt.json")
    anchors = read(folder / "fleet-anchors.json")
    require(fleet["passed"] and set(anchors) == TRACKS and len(fleet["tracks"]) == 7, "fleet")
    require({t["track"] for t in fleet["tracks"]} == TRACKS, "roster")
    for t in fleet["tracks"]:
        require(t["passed"] and t["refused_jobs"] == 0 and t["new_completed_calls"] == 0,
                t["track"])
        require(t["checkpoint_sha256"] == t["before_checkpoint_sha256"] == anchors[t["track"]],
                "checkpoint anchor")
    require(sum(t["completed_calls"] for t in fleet["tracks"]) ==
            fleet["total_completed_adapter_calls"] == 52, "call count")
    require(fleet["empirical_evaluation_calls"] == 34 and fleet["deterministic_revalidation_calls"] == 18,
            "call classification")
    lineage = read(R6 / "lineage/summary.json")
    require(lineage["parent_checkpoint"] == anchors["geometry"] and lineage["parent_unchanged"]
            and lineage["independent_child_audit"] and lineage["final_child_completed_jobs"] == 4,
            "lineage")
    require(sha(R6 / "certificate/summary.json") == SUMMARY, "direct certificate")
    summary = read(R6 / "certificate/summary.json")
    risks = []
    for profile in summary["profiles"]:
        total = Fraction(0)
        require(sorted(axis["basis"] for axis in profile["axes"]) == ["x", "z"], "axes")
        for axis in profile["axes"]:
            path = ROOT / axis["receipt"]
            require(sha(path) == axis["receipt_sha256"], "axis receipt")
            receipt = read(path)
            require(receipt["basis"] == axis["basis"] and
                    receipt["distance"] == profile["distance"], "axis identity")
            value = min(1, Fraction(receipt["finite_upper"]) + Fraction(receipt["tail_upper"]))
            require(value == Fraction(receipt["per_memory_upper"]) == Fraction(axis["upper"]), "per basis")
            total += value
        risks.append(min(1, total * 10_000_000))
        require(risks[-1] == Fraction(profile["risk_upper"]), "union")
    require(risks[2] < risks[1] < risks[0] and risks[2] > Fraction(1, 10**23), "risk ordering")
    sys.path.insert(0, str(folder))
    from partition import Domain, SHARDS
    report = read(folder / "partition-receipt.json")
    domain = Domain({int(k): v for k, v in report["location_counts"].items()})
    require(domain.total == int(report["distinct_patterns"]) and SHARDS == 10**13, "partition size")
    for shard in (0, 1, domain.total % SHARDS - 1, domain.total % SHARDS, SHARDS-1):
        a, b = domain.interval(shard)
        for rank in (a, b-1):
            require(domain.shard(rank) == shard and domain.rank(domain.unrank(rank)) == rank,
                    "partition boundary")
    print(f"{len(sources)} frozen import entries and seven archived track anchors checked")


def read_pins(path):
    """Reject missing, duplicate, non-immutable or unexpected repository pins."""
    expected = {"axiom-gtc", "non-neural-program-search", "science", "mag-grav"}
    pins = {}
    for line in path.read_text().splitlines():
        parts = line.split()
        require(len(parts) == 2, "companion pin line")
        repo, revision = parts
        require(repo in expected and repo not in pins and
                re.fullmatch(r"[0-9a-f]{40}", revision), "companion pin identity")
        pins[repo] = revision
    require(set(pins) == expected, "companion pin roster")
    return pins


def archive_identity_report():
    """Compare portable source bytes with archived evidence identity, never migrate."""
    r = read(R6 / "optimizer/fleet-receipt.json")
    geom = next(t for t in r["tracks"] if t["track"] == "geometry")
    originals = {
        "optimizer/engine.py": r["engine_sha256"],
        "optimizer/run_all.py": r["source_sha256"],
        "geometry/adapter.py": geom["incumbent_results"][0]["local_hashes"]["adapter.py"],
        "geometry/lattice.py": geom["incumbent_results"][0]["local_hashes"]["lattice.py"],
    }
    rows = {path: {"archive_source_sha256": digest, "portable_source_sha256": sha(R6 / path)}
            for path, digest in originals.items()}
    dbs = list(R6.rglob("*.sqlite"))
    return {"archived_receipt_sha256": sha(R6 / "optimizer/fleet-receipt.json"),
            "source_identity_differences": {p: v for p, v in rows.items()
                         if v["archive_source_sha256"] != v["portable_source_sha256"]},
            "sqlite_checkpoints_in_this_checkout": len(dbs),
            "archive_anchor_authorizes_portable_resume": False,
            "scope": "archived evidence and portable sources only; explicit fresh lineage required"}


def companions(pins_file=None, sibling_root=None):
    root = ROOT.parents[1]
    siblings = sibling_root or root.parent
    pins = read_pins(pins_file or root / "scripts/research-project-pins.txt")
    for repo, pin in pins.items():
        head = subprocess.check_output(["git", "-C", siblings / repo, "rev-parse", "HEAD"], text=True).strip()
        require(head == pin, repo)
    def same(one, two):
        require(one.read_bytes() == two.read_bytes(), str(two))
    for src in R6.glob("*/*.cpp"):
        same(src, siblings / "axiom-gtc/research/nexus-qec" / src.name)
    sci = siblings / "non-neural-program-search/research/nexus-qec"
    same(R6 / "geometry/lattice.py", sci / "lattice.py")
    require((sci / "candidates.py").read_text().split("SHOTS = 16000\n")[1].strip()
            in (R6 / "geometry/adapter.py").read_text(), "candidate generator drift")
    summary = R6 / "certificate/summary.json"
    same(summary, siblings / "mag-grav/research/nexus-qec/summary.json")
    science = siblings / "science/tests/nexus_qec"
    same(summary, science / "summary.json")
    for row in read(summary)["profiles"]:
        for axis in row["axes"]:
            same(ROOT / axis["receipt"], science / Path(axis["receipt"]).name)
    print("All four pinned companion source and receipt checks passed")


def tests():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name in read(ROOT / "sources.json"):
            (base / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, base / name)
        for group, script in [("optimizer", "test_engine"), ("audit", "test_verdict"),
                              ("lineage", "test_lineage"), ("geometry", "test_geometry"),
                              ("decoder", "test_decoder"), ("joint", "test_joint"),
                              ("certificate", "test_native_bound")]:
            subprocess.run([sys.executable, "-B", script + ".py"],
                           cwd=base / R6.name / group, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("use Python without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--companions", action="store_true")
    parser.add_argument("--tests", action="store_true")
    parser.add_argument("--pins", type=Path, help="explicit four-repository candidate pin file")
    parser.add_argument("--companion-root", type=Path, help="directory containing exact companion checkouts, default repository parent")
    parser.add_argument("--archive-identity", action="store_true", help="report archived versus portable source identity and checkpoint presence")
    args = parser.parse_args()
    if (args.pins is not None or args.companion_root is not None) and not args.companions:
        parser.error("--pins and --companion-root require --companions")
    evidence()
    if args.archive_identity:
        print(json.dumps(archive_identity_report(), indent=2, sort_keys=True))
    if args.companions:
        companions(args.pins, args.companion_root)
    if args.tests:
        tests()
