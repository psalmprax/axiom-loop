"""Small integration contracts for four local checkouts. No credentials or network needed."""
import json
import numpy as np
from axiom_gtc.hierarchical_design import plan
from axiom_loop.investigation.feedback_search import solve
from axiom_loop.investigation.active_queries import make_table
from omega.joint_calibration import coupled_plan
from omega.phase_design import STATES
from scientia_x import DiscoveryProblem
from scientia_x.validated_archive import ValidatedArchive
from scientia_x.witness_search import search, verify
import dsl


def run():
    # A label that separates reversing and sorting must resolve the GTC table too.
    programs = [(0,), (1,)]
    probes = [(2, 1), (3, 1, 2)]
    table = make_table(programs, probes)
    policy = plan(table, table, [1, 1], depth=1)
    if policy['cost'] != 1 or policy['policy']['action'] != 1:
        raise ArithmeticError('GTC split')
    r = solve([[2, 1], [4, 3]], [[1, 2], [3, 4]], depth=1, observe=sorted, budget=1)
    if r['answer'] != (1,) or dsl.run(r['answer'], [1, 3, 2]) != [1, 2, 3]:
        raise ArithmeticError('independent list DSL disagreement')
    task = DiscoveryProblem('demo', ('x',), ({'x': 1}, {'x': -3}), (2, -2))
    b = ValidatedArchive('integration')
    receipt = search(task).receipt
    b.learn(task, receipt)
    revived = b.load(*b.snapshot(), project='integration')
    if revived.solve(task)[2] != verify(task, receipt):
        raise ArithmeticError('changed symbolic answer')
    # A diagnostic phase-only observation leaves the loss class unresolved.
    phase = np.arange(len(STATES))[None, :]//3
    yes = coupled_plan(phase, phase, [1], [285], depth=2, bias=.001)
    no = coupled_plan(phase, phase, [1], [285], depth=2, bias=.005)
    if yes['design']['cost'] != 3 or no['design']['status'] != 'infeasible_at_depth':
        raise ArithmeticError('uncertain calibration admitted or valid design lost')
    return dict(phase_and_calibration_cost=yes['design']['cost'], uncertain=no['design']['status'],
                dsl_answer=r['answer'], oracle_labels=len(r['queries']), memory_verified=True)


if __name__ == '__main__':
    print(json.dumps(run()))
