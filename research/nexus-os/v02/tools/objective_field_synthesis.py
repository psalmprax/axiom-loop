"""Host bounded objective adapter: exact GF4096 multiplication, no arbitrary synthesis."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

POLY = 0x1053
SCHEMA = 'nexus-objective-field-v1'
SIGNATURE = {
    'name': 'field_multiply', 'inputs': ['GF<4096>', 'GF<4096>'],
    'output': 'GF<4096>', 'ensure': 'result == a * b',
    'minimize': ['quantum_gates', 'ancilla_qubits', 'computational_cost'],
    'certify': 'exact',
}
RANK_DIR = Path('research/narrow889-multirow/rank42')
CHART_PATH = Path('research/decoder_gauge_r2/rank/rank-r6-fixture.json')
Gate = list[int]


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def field_mul(a: int, b: int) -> int:
    result = 0
    for _ in range(12):
        if b & 1:
            result ^= a
        b >>= 1
        a <<= 1
        if a & 4096:
            a ^= POLY
    return result


def valid_gate(g: Gate) -> bool:
    if not isinstance(g, list) or not all(type(v) is int for v in g):
        return False
    if len(g) == 3 and g[0] == 33:
        _, a, b = g
        return 0 <= a < 36 and 0 <= b < 36 and a != b and a // 12 == b // 12
    if len(g) == 4 and g[0] == 49:
        _, a, b, c = g
        return 0 <= a < 12 and 12 <= b < 24 and 24 <= c < 36
    return False


def expected_anf() -> list[set[int]]:
    q = [{1 << i} for i in range(36)]
    for i in range(12):
        for j in range(12):
            value = field_mul(1 << i, 1 << j)
            for k in range(12):
                if value >> k & 1:
                    q[24 + k].add((1 << i) | (1 << (12 + j)))
    return q


EXPECTED = expected_anf()


def verify(gates: list[Gate]) -> bool:
    """Independent literal symbolic replay over Boolean ANF on arbitrary dirty z."""
    if not isinstance(gates, list) or len(gates) > 4096:
        return False
    q = [{1 << i} for i in range(36)]
    for g in gates:
        if not valid_gate(g):
            return False
        if g[0] == 33:
            _, a, b = g
            q[b] ^= q[a]
        else:
            _, a, b, c = g
            # Genuine polynomial multiplication by symmetric difference of
            # monomials (Boolean x_i^2=x_i), independent of native theorem check.
            for x in q[a]:
                for y in q[b]:
                    m = x | y
                    if m in q[c]:
                        q[c].remove(m)
                    else:
                        q[c].add(m)
    return q == EXPECTED


def execute(gates: list[Gate], a: int, b: int, z: int) -> int:
    bits = a | (b << 12) | (z << 24)
    for g in gates:
        control = (bits >> g[1]) & 1
        if len(g) == 4:
            control &= (bits >> g[2]) & 1
        bits ^= control << g[-1]
    return bits


def cost(gates: list[Gate]) -> dict[str, int]:
    return {'quantum_gates': len(gates), 'ancilla_qubits': 0,
            'computational_cost': len(gates), 'ccx': sum(g[0] == 49 for g in gates),
            'cx': sum(g[0] == 33 for g in gates), 'wires': 36}


def dominates(a: dict[str, int], b: dict[str, int]) -> bool:
    keys = ('quantum_gates', 'ancilla_qubits', 'computational_cost', 'ccx', 'wires')
    return all(a[k] <= b[k] for k in keys) and any(a[k] < b[k] for k in keys)


def bit_positions(n: int) -> list[int]:
    return [i for i in range(12) if n >> i & 1]


def rank_naive(terms: list[list[int]]) -> list[Gate]:
    result = []
    for term in terms:
        a, b, c = [bit_positions(x) for x in term]
        pre = [[33, j, a[0]] for j in a[1:]]
        pre += [[33, 12+j, 12+b[0]] for j in b[1:]]
        pre += [[33, 24+c[0], 24+j] for j in c[1:]]
        result += pre + [[49, a[0], 12+b[0], 24+c[0]]] + pre[::-1]
    return result


def schoolbook() -> list[Gate]:
    return [[49, i, 12+j, 24+k]
            for i in range(12) for j in range(12)
            for k in bit_positions(field_mul(1 << i, 1 << j))]


def inverse_chart(columns: list[int]) -> list[Gate]:
    # row matrix A, convert polynomial bits to chart coordinate A^{-1}x.
    rows = [sum(((c >> i) & 1) << j for j, c in enumerate(columns)) for i in range(12)]
    out = []
    def cx(src: int, dst: int) -> None:
        rows[dst] ^= rows[src]
        out.append([33, src, dst])
    for i in range(12):
        if not rows[i] >> i & 1:
            j = next(j for j in range(i+1, 12) if rows[j] >> i & 1)
            cx(j, i); cx(i, j); cx(j, i)
        for j in range(12):
            if j != i and rows[j] >> i & 1:
                cx(i, j)
    if rows != [1 << i for i in range(12)]:
        raise ValueError('chart not invertible')
    return out


def portfolio(repo_root: Path) -> tuple[dict[str, list[Gate]], dict[str, str]]:
    rank = repo_root / RANK_DIR
    plan = json.loads((rank/'prior-plan.json').read_text())
    candidates = {'schoolbook': schoolbook(),
                  'rank42_reset': rank_naive(plan['terms']),
                  'rank42_moving_incumbent': json.loads((rank/'literal-ops.json').read_text())}
    charts = json.loads((repo_root/CHART_PATH).read_text())['rows']
    identity = [1 << i for i in range(12)]
    for row in charts:
        source = row['payload']; f = source['field']
        if f['polynomial'] != POLY or f['right_to_poly'] != identity or f['poly_to_out'] != identity:
            raise ValueError('unsupported source chart')
        pre = inverse_chart(f['left_to_poly'])
        body = [[{'CX':33,'CCX':49}[g[0]], *g[1:]] for g in source['gates']]
        candidates[f"r6_chart{row['label']}_canonicalized"] = pre + body + pre[::-1]
    for name,g in candidates.items():
        if not verify(g):
            raise ValueError(f'portfolio source exact proof failed: {name}')
    hashes = {str(RANK_DIR/'prior-plan.json'):sha(rank/'prior-plan.json'),
              str(RANK_DIR/'literal-ops.json'):sha(rank/'literal-ops.json'),
              str(CHART_PATH):sha(repo_root/CHART_PATH)}
    return candidates, hashes


def check_run(objective: dict[str, Any]) -> None:
    if objective != SIGNATURE:
        raise ValueError('unsupported objective signature; no synthesis authorization')


def safe_write(path: Path, payload: dict[str, Any]) -> None:
    # atomic same directory write, fsync both file and directory.
    import os
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(payload, f, indent=2, sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
            f.close();os.replace(temp,path)
            fd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
        finally:
            temp.unlink(missing_ok=True)


def native_search(binary: Path, source: list[Gate], trials: int, seed: int) -> tuple[list[Gate], dict[str, int], float]:
    data = ''.join(' '.join(map(str,g))+'\n' for g in source)
    start = time.perf_counter()
    proc = subprocess.run([str(binary.resolve()),str(trials),str(seed)],input=data,text=True,capture_output=True,check=True,timeout=60)
    wall = time.perf_counter()-start
    gates = [list(map(int,l.split())) for l in proc.stdout.splitlines()]
    stats = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',proc.stderr)}
    if not verify(gates) or stats.get('final') != len(gates) or stats.get('original') != len(source) or stats.get('trials') != trials:
        raise ValueError('independent source verification failed')
    if stats['admitted']+stats['proof_rejected']+stats['not_improved'] != trials:
        raise ValueError('incomplete search accounting')
    return gates,stats,wall


def run(repo_root: Path, checkpoint: Path, binary: Path, trials: int = 20_000,
        rounds: int = 1, objective: dict[str, Any] | None = None) -> dict[str, Any]:
    import fcntl
    check_run(SIGNATURE if objective is None else objective)
    if type(trials) is not int or not 1 <= trials <= 100_000 or type(rounds) is not int or not 1 <= rounds <= 10:
        raise ValueError('invalid fixed work budget')
    candidates,hashes = portfolio(repo_root)
    hashes['native_binary']=sha(binary);hashes['host_source']=sha(Path(__file__))
    hashes['native_source']=sha(Path(__file__).parent.parent/'rust/objective_field.rs')
    baseline = {k:cost(v) for k,v in candidates.items()}
    incumbent = candidates['rank42_moving_incumbent']
    for g in candidates.values():
        if dominates(cost(g),cost(incumbent)):incumbent=g
    checkpoint.parent.mkdir(parents=True,exist_ok=True)
    with checkpoint.with_suffix(checkpoint.suffix+'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if checkpoint.exists():
            previous = json.loads(checkpoint.read_text())
            if previous.get('schema') != SCHEMA or previous.get('source_hashes') != hashes or previous.get('objective') != SIGNATURE:
                raise ValueError('checkpoint provenance mismatch, refusing stale resume')
            if previous.get('baseline') != baseline or not verify(previous['best_gates']) or digest(previous['best_gates']) != previous['best_sha256'] or cost(previous['best_gates']) != previous['best_cost']:
                raise ValueError('checkpoint semantic or accounting mismatch')
            if previous['best_cost'] != cost(incumbent) and not dominates(previous['best_cost'],cost(incumbent)):
                raise ValueError('checkpoint not Pareto admitted')
            if type(previous.get('generation')) is not int or previous['generation'] != len(previous['history']):
                raise ValueError('checkpoint generation/history mismatch')
            if previous['generation']<1 or previous['history'][-1].get('best_sha256')!=previous['best_sha256']:
                raise ValueError('checkpoint lineage mismatch')
            state = previous
        else:
            state = {'schema':SCHEMA,'objective':SIGNATURE,'source_hashes':hashes,'baseline':baseline,
                     'generation':0,'history':[],'best_gates':incumbent,'best_cost':cost(incumbent),
                     'best_sha256':digest(incumbent)}
        for _ in range(rounds):
            generation=state['generation']+1
            prev=digest(state)
            # Unique deterministic seed bound to incumbent/iteration. Resume never restarts.
            seed=int(digest([state['best_sha256'],generation])[:16],16) or 1
            old=state['best_cost']
            trial,stats,wall=native_search(binary,state['best_gates'],trials,seed)
            admitted=dominates(cost(trial),old)
            if admitted:
                state['best_gates']=trial;state['best_cost']=cost(trial);state['best_sha256']=digest(trial)
            state['generation']=generation
            state['history'].append({'generation':generation,'parent_sha256':prev,'seed':seed,'work':stats,
                                     'native_wall_s':wall,'previous_cost':old,'candidate_cost':cost(trial),
                                     'promoted':admitted,'best_sha256':state['best_sha256']})
            safe_write(checkpoint,state)
        return state


def fresh_verify(gates: list[Gate], seed: int = 2027010109) -> dict[str, Any]:
    assert verify(gates)
    rng=random.Random(seed)
    for _ in range(256):
        a,b,z=(rng.randrange(4096) for _ in range(3))
        assert execute(gates,a,b,z)==a|(b<<12)|((z^field_mul(a,b))<<24)
    bad=sum(not verify(gates[:i]+gates[i+1:]) for i in range(len(gates)))
    # An omitted redundant gate can be harmless, do not mislabel it as failed test.
    malformed=[[[33,0,12]], [[49,0,1,24]], [[33,0,36]], [[33,True,1]], [[49,0,12,24,1]]]
    assert all(not verify(g) for g in malformed)
    return {'fresh_seed':seed,'fresh_dirty_state_checks':256,'boolean_anf_exact':True,
            'bilinear_basis_pairs':144,'analytic_basis_domain':2**36,
            'isolated_gate_omissions_rejected':bad,'omissions_checked':len(gates),
            'invalid_shape_controls_rejected':len(malformed)}


def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo-root',required=True,type=Path);ap.add_argument('--checkpoint',required=True,type=Path)
    ap.add_argument('--binary',type=Path);ap.add_argument('--rustc',default='rustc')
    ap.add_argument('--trials',type=int,default=20000);ap.add_argument('--rounds',type=int,default=1)
    ap.add_argument('--receipt',type=Path);args=ap.parse_args()
    def process(binary:Path) -> None:
        state=run(args.repo_root,args.checkpoint,binary,args.trials,args.rounds)
        receipt={'generation':state['generation'],'best_cost':state['best_cost'],'best_sha256':state['best_sha256'],
                 'baseline':state['baseline'],'source_hashes':state['source_hashes'],'history':state['history'],
                 'verification':fresh_verify(state['best_gates'])}
        if args.receipt:safe_write(args.receipt,receipt)
        print(json.dumps(receipt,indent=2,sort_keys=True))
    if args.binary:
        process(args.binary)
    else:
        with tempfile.TemporaryDirectory() as td:
            binary=Path(td)/'objective_field'
            subprocess.run([args.rustc,'-C','opt-level=3','-C','overflow-checks=yes',str(Path(__file__).parent.parent/'rust/objective_field.rs'),'-o',str(binary)],check=True)
            process(binary)
if __name__=='__main__':main()
