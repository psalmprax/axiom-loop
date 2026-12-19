"""A finite search language. Evolve stage order and quotas in a separate interpreter.

The child accepts numerical traces only. A program is a sequence of TRY
instructions over fixed proposal sources. No Python source, file paths,
judge objects or calls to user code are representable in the language.
"""
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCES = ("lookup", "law", "repair", "compose", "net", "enumerate")
DEFAULT = {
    "nnps": [["lookup", 24], ["repair", 64], ["compose", 80], ["net", 2200], ["enumerate", 3000]],
    "mag": [["law", 24], ["lookup", 48], ["repair", 64], ["compose", 100], ["enumerate", 1500]],
}
SETUP = dict(lookup=420, law=150, repair=300, compose=250, net=1400, enumerate=50)


def validate(code, domain):
    if not isinstance(code, list) or len(code) != len(DEFAULT[domain]):
        raise ValueError("invalid code size")
    expected = {name for name, _ in DEFAULT[domain]}
    for op, quota in code:
        if op not in expected or type(quota) is not int or not 1 <= quota <= 4096:
            raise ValueError("invalid instruction")
        expected.remove(op)
    return code


def replay(code, traces, unit):
    total = 0
    for trace in traces:
        spent = 0
        for op, quota in code:
            hit, count = trace[op]
            spent += SETUP[op] + unit * min(count, quota)
            if 0 < hit <= quota:
                break
        else:
            spent += 120000
        total += spent
    return total


def evolve(domain, traces, seed, start):
    rng = random.Random(seed)
    best = validate(start, domain)
    unit = 13 if domain == "nnps" else 24
    loss = replay(best, traces, unit)
    for _ in range(64):
        child = [list(row) for row in best]
        i, j = rng.sample(range(len(child)), 2)
        if rng.random() < .5:
            child[i], child[j] = child[j], child[i]
        else:
            child[i][1] = rng.choice([8, 24, 64, 128, 512, 2048, 3500])
        score = replay(child, traces, unit)
        if score < loss:
            best, loss = child, score
    return best


def isolated(domain, traces, seed, start):
    payload = json.dumps([domain, traces, seed, start])
    if len(payload) > 256000:
        raise ValueError("too much trace data")
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run([sys.executable, "-IS", str(Path(__file__).resolve())],
                                cwd=work, env={}, input=payload, text=True, capture_output=True,
                                timeout=5, check=True)
    return validate(json.loads(result.stdout), domain)


if __name__ == "__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_AS, (128 << 20, 128 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (8, 8))
    print(json.dumps(evolve(*json.load(sys.stdin))))
