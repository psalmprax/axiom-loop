"""Reproduce conjugate search, integer lift diagnostics, and joint selection."""

import argparse
import json
from pathlib import Path

from apedp_dyn.axiom_ir_certificate import verify_ff
from axiom_gtc.axiom_ir_ff import multiply_xor
from axiom_gtc.axiom_ir_orbit import conjugates, minor_screen
from scientia_x.omega_ir_equalities import saturate

from axiom_loop.ir.compiler import import_ff_payload
from axiom_loop.ir.dialects import TensorNetwork, compile_network
from axiom_loop.ir.joint import alternative, extract


def panel(folder):
    result = {}
    jobs = []
    offset = 0
    for degree in (12, 24):
        src = json.loads((folder / f"gf{degree}-r2-final-mul.json").read_bytes())
        _, circuit, _ = import_ff_payload(src)
        verification = verify_ff(src)
        data = src["source_tensor"]
        rows = []
        choices = [alternative(circuit, [0])]
        for k, terms in conjugates(src["field"], data, src["terms"]):
            proposed = multiply_xor(
                src["field"], data, policy="greedy", seed=k, terms=terms
            )
            proof = verify_ff(proposed)
            _, c, _ = import_ff_payload(proposed)
            if proof["source_tensor_sha256"] != verification["source_tensor_sha256"]:
                raise ValueError("changed reference")
            choices.append(alternative(c, [0]))
            rows.append(
                {
                    "power": k,
                    "gates": len(c.gates),
                    "ccx": proof["resources"]["ccx"],
                    "circuit": c.id,
                }
            )
        e = saturate(src["terms"], 128)
        result[str(degree)] = {
            "incumbent": len(circuit.gates),
            "alternatives": rows,
            "rank_search": {
                "status": e["status"],
                "states": e["states"],
                "rank": e["cost"][0],
            },
            "flattenings": minor_screen(data),
        }
        jobs.append(
            {
                "wires": list(range(offset, offset + 3 * degree)),
                "reference": src["gates"],
                "choices": choices,
            }
        )
        offset += 3 * degree
    selected = extract(jobs, offset, 0)
    result["joint"] = {k: v for k, v in selected.items() if k != "stream"}
    result["examples"] = {}
    # Convolution of two binary vectors and the product of two subset parities.
    for name, tn in [
        (
            "binary_convolution",
            TensorNetwork(
                (3, 3, 5),
                tuple(
                    (1 << i, 1 << j, 1 << (i + j)) for i in range(3) for j in range(3)
                ),
            ),
        ),
        (
            "parity_product",
            TensorNetwork(
                (3, 2, 1),
                tuple((1 << i, 1 << j, 1) for i in range(3) for j in range(2)),
            ),
        ),
    ]:
        proof, plan = compile_network(tn)
        result["examples"][name] = {
            "proof": proof,
            "plan": plan,
            "reference_terms": len(tn.terms),
        }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.write_text(json.dumps(panel(a.folder), indent=2) + "\n")
