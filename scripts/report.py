"""Print the comparison results as markdown: python scripts/report.py runs/exp1 [runs/exp2 ...]"""
import json
import sys
from pathlib import Path

for out in map(Path, sys.argv[1:]):
    res = json.loads((out / "results.json").read_text())
    plan = json.loads((out / "preregistration.json").read_text())
    mlp = json.loads((out / "mlp_baseline.json").read_text()) if (out / "mlp_baseline.json").exists() else {}
    print(f"\n## {out.name}: arms {', '.join(plan['arms'])}; {plan['minutes']} minutes each; budget {plan['budget']}\n")
    for seed, r in res["seeds"].items():
        n = r["n_test"]
        print(f"### seed {seed} ({n} fresh test tasks per project)\n")
        print("| system | program tasks solved | mag-grav solved | modelled s | real s |\n|---|---|---|---|---|")
        for name, row in r["solved"].items():
            print(f"| {name} | {row['nnps']} | {row['mag']} | {row['ticks_s']:.1f} | {row['real_s']:.1f} |")
        t = r["tight_enumerator"]
        print(f"| tight enumerator, equal real time | {t['nnps']} | {t['mag']} | | |")
        if seed in mlp:
            m = mlp[seed]
            print(f"| project's MLP proposer ({m['n_train']} labelled tasks, {m['microseconds_per_call']:.0f} us/call, rule {m['priority']}) "
                  f"| {m['solved']} | n/a | {m['ticks_s']:.1f} | {m['real_s']:.1f} |")
        if r.get("audit"):
            print("\n| system | NNPS correct | mag-grav correct | shortlist pops | checks | model calls |")
            print("|---|---|---|---|---|---|")
            for name, a in r["audit"].items():
                totals = [sum(x[k] for x in a.values()) for k in ("retrieved", "verifies", "forwards")]
                print(f"| {name} | {a['nnps']['correct']} | {a['mag']['correct']} | "
                      f"{totals[0]} | {totals[1]} | {totals[2]} |")
        print("\n| self vs | budgets saved (of %d) | p (mean cost lower) | solved only by self / only by other | p (solves more) | faster / slower |\n|---|---|---|---|---|---|" % (2 * n))
        for other, p in r["paired_self_vs"].items():
            print(f"| {other} | {p['budgets_saved']:+.1f} | {p['p_mean_cost_lower']:.4f} | {p['solved_only_by_self']} / {p['solved_only_by_other']} "
                  f"| {p['p_solves_more']:.4f} | {p['faster']} / {p['slower']} |")
        if r["paired_self_vs"] and all("wall_seconds_saved" in p for p in r["paired_self_vs"].values()):
            print("\n| self vs | seconds saved on the stopwatch | p (wall time lower) | comparable in ticks |\n|---|---|---|---|")
            for other, p in r["paired_self_vs"].items():
                print(f"| {other} | {p['wall_seconds_saved']:+.2f} | {p['p_wall_lower']:.4f} | "
                      f"{'yes' if p['ticks_comparable'] else 'no'} |")
        print("\ngenerations:", r["generations"], "| certificate attempts, certified, promotions:",
              {a: [c["tests"], c["certified"], c["promotions"]] for a, c in r["certificates"].items()})
        for arm, s in r["systems"].items():
            if arm.startswith("blind") and arm != "blind-tuned":
                continue
            print(f"- {arm}: weights {s['weights']}; " + "; ".join(
                f"{d}: priority `{x['priority']}`, consult `{x['consult']}`, {'model' if x['use'] and s['weights'] else 'blind'}" for d, x in s["rules"].items())
                + (f"; genes {s['genes']}" if s.get("genes") else ""))
        if r["self_steps"]:
            print("\nself arm, certified systems over time:")
            for st in r["self_steps"]:
                row = r["solved"][st["name"]]
                print(f"- minute {st['minutes']:.1f} (generation {st['generation']}): solved {row['nnps']} + {row['mag']}; " + "; ".join(
                    f"{d}: `{x['priority']}` | `{x['consult']}` | {'model' if x['use'] else 'blind'}" for d, x in st["rules"].items())
                    + (f"; edit {st['edit']}" if st.get("edit") else ""))
        if r.get("self_solved_by_prompt_novelty"):
            print("\nself arm, solved by whether the test prompt was already in its training pool:", r["self_solved_by_prompt_novelty"])
        print()
    if "proposal_quality" in res:
        print("rule proposals by source (scored on development tasks):", json.dumps(res["proposal_quality"]["overall"]))
        print("from generation 2 on [beat the current rule, proposals]:", json.dumps(res["proposal_quality"].get("from_generation_2")),
              "| model vs random, Fisher exact p:", res["proposal_quality"].get("model_vs_prior_fisher_p"))
