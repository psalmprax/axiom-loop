"""CPU batch proposal engine. Neither task sources nor judge labels enter stdin."""
from contextlib import contextmanager
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from ..research.verify import execute


@contextmanager
def engine():
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/'bridge'
        root = Path(__file__).resolve().parents[1]
        source = (root/'deep/frontier.cpp').read_text()
        prefix, entry, _ = source.partition('\nint main() {')
        if not entry:
            raise ValueError('frontier interpreter layout changed')
        (Path(tmp)/'frontier_impl.hpp').write_text(prefix)
        subprocess.run(['c++', '-O3', '-std=c++17', '-I', tmp, str(Path(__file__).with_suffix('.cpp')),
                        '-o', str(exe)], check=True)
        yield exe


def propose(exe, tasks, *, width=256, depth=25, budget=180000, bridge=True, mode=0, weights=None, macros=None, cpu_us=None):
    if (type(bridge) is not bool or type(mode) is not int or mode not in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
            or not 1 <= len(tasks) <= 10000 or type(width) is not int or not 1 <= width <= 4096
            or type(depth) is not int or not 1 <= depth <= 25
            or type(budget) is not int or not 100 <= budget <= 6000000):
        raise ValueError('invalid search settings')
    w_tokens = []
    if mode in (5, 6):
        if weights is None or len(weights) != 6:
            raise ValueError('mode 5/6 requires 6-tuple MLP weights (w1, b1, wv, bv, wp, bp)')
        w1, b1, wv, bv, wp, bp = weights
        if (len(w1) != 32 or any(len(r) != 16 for r in w1) or len(b1) != 32
                or len(wv) != 32 or len(wp) != 24 or any(len(r) != 32 for r in wp) or len(bp) != 24):
            raise ValueError('invalid guided MLP weight shapes')
        w_tokens = (
            [f'{float(v):.8g}' for r in w1 for v in r]
            + [f'{float(v):.8g}' for v in b1]
            + [f'{float(v):.8g}' for v in wv]
            + [f'{float(bv):.8g}']
            + [f'{float(v):.8g}' for r in wp for v in r]
            + [f'{float(v):.8g}' for v in bp]
        )
    if mode == 7:
        mac_list = list(macros) if macros is not None else []
        if len(mac_list) > 32:
            raise ValueError('at most 32 macros supported')
        encoded_macs = []
        for m in mac_list:
            if not 2 <= len(m) <= 4 or any(type(op) is not int or not 0 <= op < 24 for op in m):
                raise ValueError('each macro must be 2..4 valid op indices')
            encoded_macs.append(''.join(chr(97 + op) for op in m))
        w_tokens = [str(len(encoded_macs)), *encoded_macs]
    stream = [str(len(tasks))]
    for xs, ys in tasks:
        stream.extend(map(str, [width, depth, budget, int(bridge), mode]))
        for rows in (xs, ys):
            if len(rows) != 5:
                raise ValueError('require five examples')
            for row in rows:
                if len(row) > 9 or any(type(x) is not int or abs(x) > 10**9 for x in row):
                    raise ValueError('invalid list')
                stream.extend(map(str, [len(row), *row]))
        if w_tokens:
            stream.extend(w_tokens)
    if cpu_us is not None and (type(cpu_us) is not int or not 1000 <= cpu_us <= 10000000):
        raise ValueError('invalid CPU allowance')
    command=[str(exe)]+([] if cpu_us is None else ['--cpu-us',str(cpu_us)])
    proc = subprocess.run(command, input=' '.join(stream), capture_output=True,
                          text=True, timeout=600, check=True)
    records = []
    for line, (xs, ys) in zip(proc.stdout.splitlines(), tasks, strict=True):
        steps, joins, hits, *encoded = line.split()
        fits = [tuple(ord(c)-97 for c in p) for p in encoded]
        if (len(fits) > 64 or int(steps) > budget or int(joins) > budget
                or any(not 1 <= len(p) <= depth or any(execute(p, x) != list(y)
                       for x, y in zip(xs, ys)) for p in fits)):
            raise ArithmeticError('invalid native proposal')
        records.append(dict(steps=int(steps), joins=int(joins), bridges=int(hits), fits=fits))
    return records
