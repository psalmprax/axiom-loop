"""Small, bounded native search over all five visible examples."""
import subprocess
from pathlib import Path

from ..core import IntegrityError
from ..research import verify
from ..domains import nnps


def build(path):
    path = Path(path).resolve()
    src = Path(__file__).with_name("frontier.cpp")
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3",
                    str(src), "-o", str(path)], check=True, timeout=90)
    return path


def search(binary, task, length=25, width=4096, transitions=2000000, alternate=False):
    if any(type(x) is not int or not 1 <= x <= cap for x, cap in
           ((length, 25), (width, 12000), (transitions, 4000000))):
        raise ValueError("invalid native limits")
    items = [length, width, transitions, int(alternate)]
    for key in ("ins", "outs"):
        if len(task[key]) != 5:
            raise ValueError("expected exactly five visible examples")
        for row in task[key]:
            if len(row) > 12 or any(type(x) is not int or abs(x) > 10**9 for x in row):
                raise ValueError("invalid list input")
            items.extend([len(row), *row])
    reply = subprocess.run([str(Path(binary).resolve())], input=" ".join(map(str, items))+"\n",
                           text=True, capture_output=True, timeout=20, check=True)
    steps, *ops = map(int, reply.stdout.split())
    if not 0 <= steps <= transitions or len(ops) > length:
        raise IntegrityError("out of bounds search result")
    if not ops:
        return None, steps
    answer = (*ops, nnps.END)
    if not (verify.replay("nnps", task, answer) and nnps.verify(task, ops)):
        raise IntegrityError("incorrect native result")
    return answer, steps
