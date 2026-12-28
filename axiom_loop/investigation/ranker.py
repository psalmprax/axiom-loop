"""Train a model to choose which intermediate states a beam keeps: pre-training, post-training, reinforcement learning.

Study only. Needs PyTorch; everything (interpreter, search, training) runs in batches on one device.
Protocol and results: docs/training.md. Nothing here can promote anything, and no normal solver imports it.
"""

import argparse
import json
import math
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

LEN, OPS, ROWS, SIZE, CAP = 25, 24, 5, 9, 10**9
UNDO = (0, 2, 3, 4, 5, 7, 8, 18, 23)
FE, FG = 131, 8


# ---- the list language, on batches: x [B, R, 9] padded with zeros, n [B, R] ----
def compact(x, keep):
    order = torch.argsort((~keep).long(), dim=-1, stable=True)
    n = keep.sum(-1)
    return torch.gather(x * keep, -1, order), n


def prim(k, x, n):
    """Operation k on every row. Returns new x, new n, and which rows stay within the value cap."""
    j = torch.arange(SIZE, device=x.device).expand_as(x)
    m = n.unsqueeze(-1)
    on = j < m

    def pick(index, count):
        inside = j < count.unsqueeze(-1)
        return torch.gather(x, -1, index.clamp(0, SIZE - 1)) * inside, count

    if k == 0:
        x, n = pick(m - 1 - j, n)
    elif k == 1:
        x = torch.sort(torch.where(on, x, 2 * CAP), -1).values * on
    elif k in (2, 3):
        x = (x + (1 if k == 2 else -1)) * on
    elif k in (4, 5):
        x = x * (k - 2)
    elif k == 6:
        x = torch.div(x, 2, rounding_mode="floor")
    elif k == 7:
        x = -x
    elif k == 8:
        x = x * x
    elif k == 9:
        x = x.abs()
    elif k in (10, 11, 12, 13):
        keep = (x % 2 == 0, x % 2 != 0, x > 0, x < 0)[k - 10]
        x, n = compact(x, keep & on)
    elif k in (14, 15):
        x, n = pick(j, n.clamp(max=k - 12))
    elif k in (16, 17):
        x, n = pick(j + k - 15, (n - (k - 15)).clamp(min=0))
    elif k == 18:
        x = torch.cumsum(x, -1) * on
    elif k == 19:
        x = torch.cummax(torch.where(on, x, -2 * CAP), -1).values * on
    elif k == 20:
        same = (x.unsqueeze(-1) == x.unsqueeze(-2)) & on.unsqueeze(-2)
        before = torch.ones(SIZE, SIZE, dtype=torch.bool, device=x.device).tril(-1)
        x, n = compact(x, ~(same & before).any(-1) & on)
    elif k == 21:
        n = (n - 1).clamp(min=0)
        x = (torch.roll(x, -1, -1) - x) * (j < n.unsqueeze(-1))
    elif k == 22:
        x, n = pick(j, (n - 1).clamp(min=0))
    elif k == 23:
        x, n = pick(torch.where(j + 1 < m, j + 1, 0), n)
    return x, n, (x.abs() <= CAP).all(-1)


def expand(x, n):
    out = [prim(k, x, n) for k in range(OPS)]
    return tuple(torch.stack(part, 1) for part in zip(*out))


def apply_each(x, n, op):
    """A different operation for every item; -1 leaves the item alone."""
    x, n, ok = x.clone(), n.clone(), torch.ones(len(x), dtype=torch.bool, device=x.device)
    for k in op.unique().tolist():
        if k >= 0:
            i = (op == k).nonzero().squeeze(-1)
            a, b, c = prim(k, x[i], n[i])
            x[i], n[i], ok[i] = a, b, c.all(-1)
    return x, n, ok


def replay(x, n, programs):
    """Run one program per item. Items that overflow are marked."""
    width = max(map(len, programs), default=0)
    table = torch.tensor([list(p) + [-1] * (width - len(p)) for p in programs], device=x.device).reshape(len(programs), width)
    good = torch.ones(len(x), dtype=torch.bool, device=x.device)
    for step in range(width):
        x, n, ok = apply_each(x, n, table[:, step])
        good &= ok
        x = x * good[:, None, None]
    return x, n, good


def back(k, x, n):
    """The one predecessor each reversible operation has, and whether it exists."""
    j = torch.arange(SIZE, device=x.device).expand_as(x)
    on, ok = j < n.unsqueeze(-1), torch.ones(x.shape[:-1], dtype=torch.bool, device=x.device)
    if k in (0, 7):
        return prim(k, x, n)
    if k in (2, 3):
        return prim(5 - k, x, n)
    if k == 23:
        return torch.gather(x, -1, torch.where(j == 0, (n.unsqueeze(-1) - 1).clamp(min=0), j - 1)) * on, n, ok
    if k == 18:
        x = (x - torch.roll(x, 1, -1) * (j > 0)) * on
    elif k in (4, 5):
        ok = (x % (k - 2) == 0).all(-1)
        x = torch.div(x, k - 2, rounding_mode="floor")
    elif k == 8:
        root = x.clamp(min=0).double().sqrt().round().long()
        ok = (root * root == x).all(-1)
        x = root
    return x, n, ok & (x.abs() <= CAP).all(-1)


class Hash:
    """64-bit sums with random odd weights. A collision can only lose a candidate: every answer is replayed."""

    def __init__(self, device):
        g = torch.Generator().manual_seed(20261223)
        self.w = (torch.randint(-(2**62), 2**62, (ROWS, SIZE + 1), generator=g) * 2 + 1).to(device)
        self.t = 0x5851F42D4C957F2D

    def __call__(self, x, n, task):
        return (x * self.w[:, :SIZE]).sum((-1, -2)) + (n * self.w[:, SIZE]).sum(-1) + task * self.t


# ---- tasks: the project's own distribution (uniform programs, the same rejection rules) ----
def inputs(shape, g, device):
    n = torch.randint(6, 10, shape, generator=g, device=device)
    x = torch.randint(-9, 10, (*shape, SIZE), generator=g, device=device)
    return x * (torch.arange(SIZE, device=device) < n.unsqueeze(-1)), n


def draw(count, g, device):
    """Programs [T, 25], inputs, and the state after every step: [T, 26, 5, 9]."""
    parts, have = [], 0
    while have < count:
        size = 131072 if count > 1000 else 1024
        prog = torch.randint(0, OPS, (size, LEN), generator=g, device=device)
        x0, n0 = inputs((size, ROWS), g, device)
        x, n = x0, n0
        for d in range(LEN):                           # lists never grow back, so hopeless programs go at once
            x, n, good = apply_each(x, n, prog[:, d])
            i = (good & ((n > 0).sum(-1) >= 4) & (n.sum(-1) >= 6)).nonzero().squeeze(-1)
            prog, x0, n0, x, n = (v[i] for v in (prog, x0, n0, x, n))
        same = (x.unsqueeze(1) == x.unsqueeze(2)).all(-1) & (n.unsqueeze(1) == n.unsqueeze(2))
        fresh = ~(same & torch.ones(ROWS, ROWS, dtype=torch.bool, device=device).tril(-1)).any(-1)
        unchanged = ((x == x0).all(-1) & (n == n0)).all(-1)
        i = ((fresh.sum(-1) >= 3) & (x.abs().amax((-1, -2)) <= 999) & ~unchanged).nonzero().squeeze(-1)
        prog, x, n = prog[i], x0[i], n0[i]
        xs, ns = [x], [n]
        for d in range(LEN):
            x, n, _ = apply_each(x, n, prog[:, d])
            xs.append(x)
            ns.append(n)
        parts.append((prog, torch.stack(xs, 1), torch.stack(ns, 1)))
        have += len(i)
    return tuple(torch.cat(p)[:count] for p in zip(*parts))


class Pool:
    """Tasks drawn in large batches and handed out in small ones."""

    def __init__(self, g, device, size=None):
        self.g, self.device, self.size, self.left = g, device, size or (4096 if device.type == "cuda" else 64), None

    def __call__(self, count):
        if self.left is None or len(self.left[0]) < count:
            self.left = draw(max(self.size, count), self.g, self.device)
        out = tuple(p[:count] for p in self.left)
        self.left = tuple(p[count:] for p in self.left)
        return out


# ---- what the model sees of a state and the wanted output ----
def soft(v):
    return torch.sign(v) * torch.log2(1 + v.abs().float()) / 8


def distances(x, n, gx, gn):
    """The two hand-made scores of the ordinary search, at a fixed depth."""
    j = torch.arange(SIZE, device=x.device)
    on = (j < gn.unsqueeze(-1)).double()
    a, b = x.double(), gx.double()
    count = on.sum((-1, -2))
    away = on * (a != b)
    mismatch = (away * (0.45 + ((a - b).abs() / (1 + b.abs())).clamp(max=1))).sum((-1, -2))
    sx, sy = (a * on).sum((-1, -2)), (b * on).sum((-1, -2))
    xx, yy, xy = (a * a * on).sum((-1, -2)), (b * b * on).sum((-1, -2)), (a * b * on).sum((-1, -2))
    scale = (count * xx - sx * sx) * (count * yy - sy * sy)
    corr = torch.where(scale > 0, ((count * xy - sx * sy).abs() / scale.clamp(min=1e-9).sqrt()).clamp(max=1), 0.0)
    gap = (n - gn).sum(-1).double()
    first = mismatch / count.clamp(min=1) + 0.6 * (1 - corr) + 0.04 * gap
    mirror = torch.gather(a, -1, (n.unsqueeze(-1) - 1 - j).clamp(0, SIZE - 1))
    tail = torch.gather(a, -1, ((n - gn).unsqueeze(-1) + j).clamp(0, SIZE - 1))
    sequence = (on * (b != a) * (b != mirror) * (b != tail)).sum((-1, -2))
    dx, dy = a - torch.roll(a, 1, -1), b - torch.roll(b, 1, -1)
    edge = (on * (j > 0) * (dx != dy) * (dx != -dy)).sum((-1, -2))
    second = (sequence + 0.45 * edge + 0.18 * mismatch) / count.clamp(min=1) + 0.3 * (1 - corr) + 0.006 * gap
    return first.float(), second.float()


def shape_of(x, n):
    j = torch.arange(SIZE, device=x.device)
    on = j < n.unsqueeze(-1)
    prev = torch.roll(x, 1, -1)
    pair = on & (j > 0)
    same = (x.unsqueeze(-1) == x.unsqueeze(-2)) & (on.unsqueeze(-1) & on.unsqueeze(-2))
    dup = same.sum((-1, -2)) > n
    far = 2 * CAP
    f = [~(pair & (x < prev)).any(-1), ~(pair & (x > prev)).any(-1), ~dup, ~(on & (x < 0)).any(-1), ~(on & (x > 0)).any(-1),
         ~(on & (x % 2 != 0)).any(-1), ~(on & (x % 2 == 0)).any(-1)]
    f = [v.float() for v in f]
    f += [soft(torch.where(on, x, -far).amax(-1)), soft(torch.where(on, x, far).amin(-1)), soft(x.sum(-1)), torch.ones_like(f[0])]
    return torch.stack(f, -1) * (n > 0).unsqueeze(-1)


def encode(x, n, gx, gn, depth):
    """Per example [C, 5, 131] and per state [C, 8] inputs."""
    j = torch.arange(SIZE, device=x.device)
    on, gon = j < n.unsqueeze(-1), j < gn.unsqueeze(-1)

    def raw(v, live, size):
        part = torch.stack([soft(v), (v % 2 != 0).float() * 2 - 1, torch.sign(v).float()], -1) * live.unsqueeze(-1)
        return part[..., :size, :].flatten(-2)

    lens = torch.stack([n, gn, n - gn], -1).float() / 9
    hot = torch.cat([F.one_hot(n, 10), F.one_hot(gn, 10)], -1).float()
    y, live, q = gx[..., :4], gon[..., :4], j[:4]
    m, g = n.unsqueeze(-1), gn.unsqueeze(-1)
    rel = []
    for at in (q.expand_as(y), m - 1 - q, m - g + q):
        inside = (at >= 0) & (at < m)
        v = torch.gather(x, -1, at.clamp(0, SIZE - 1))
        rel += [(v == y) & inside, soft((v - y).abs()) * inside]
    yy, xx, xo = y.unsqueeze(-1), x.unsqueeze(-2), on.unsqueeze(-2)
    rel += [((yy == xx) & xo).any(-1), ((yy.abs() == xx.abs()) & xo).any(-1),
            ((torch.where(xx == 0, 1, xx) != 0) & (yy % torch.where(xx == 0, 1, xx) == 0) & (xx != 0) & xo).any(-1)]
    rel = (torch.stack([v.float() for v in rel], -1) * live.unsqueeze(-1)).flatten(-2)
    m_ = torch.zeros_like(n)
    for i in range(SIZE):                              # greedy subsequence match
        want = torch.gather(gx, -1, m_.clamp(max=SIZE - 1).unsqueeze(-1)).squeeze(-1)
        m_ = m_ + ((i < n) & (m_ < gn) & (x[..., i] == want)).long()
    prefix = ((x == gx) | ~gon).all(-1) & (n >= gn)
    tail = torch.gather(x, -1, (m - g + j).clamp(0, SIZE - 1))
    suffix = ((tail == gx) | ~gon).all(-1) & (n >= gn)
    held = (((gx.unsqueeze(-1) == x.unsqueeze(-2)) & on.unsqueeze(-2)).any(-1) | ~gon).all(-1)
    ends = torch.stack([(m_ == gn).float(), torch.where(gn > 0, m_ / gn.clamp(min=1), 1.0), prefix.float(), suffix.float(), held.float()], -1)
    e = torch.cat([lens, hot, raw(x, on, SIZE), raw(gx, gon, 6), rel, shape_of(x, n), shape_of(gx, gn), ends], -1)
    a, b = distances(x, n, gx, gn)
    equal = ((x == gx).all(-1) & (n == gn)).float().mean(-1)
    twin = (x.unsqueeze(1) == x.unsqueeze(2)).all(-1) & (n.unsqueeze(1) == n.unsqueeze(2))
    gtwin = (gx.unsqueeze(1) == gx.unsqueeze(2)).all(-1) & (gn.unsqueeze(1) == gn.unsqueeze(2))
    clash = (twin & ~gtwin).any(-1).any(-1).float()
    d = depth.float()
    return e, torch.stack([d / 25, a.clamp(max=4), b.clamp(max=4), equal, clash, torch.ones_like(d), (d < 5).float(), (d > 18).float()], -1)


class Ranker(nn.Module):
    def __init__(self, h=192):
        super().__init__()
        self.a, self.b, self.c = nn.Linear(FE, h), nn.Linear(h, h), nn.Linear(h, h)
        self.d, self.e, self.o = nn.Linear(2 * h + FG, h), nn.Linear(h, h), nn.Linear(h, 1)

    def forward(self, e, g):
        v = F.gelu(self.a(e))
        v = v + F.gelu(self.b(v))
        v = v + F.gelu(self.c(v))
        z = F.gelu(self.d(torch.cat([v.mean(-2), v.amax(-2), g], -1)))
        return self.o(z + F.gelu(self.e(z))).squeeze(-1).float()


def amp(device):
    return torch.autocast("cuda", dtype=torch.float16) if device.type == "cuda" else torch.autocast("cpu", enabled=False)


@torch.no_grad()
def score(kind, net, x, n, gx, gn, d, g, chunk=131072):
    if kind == "random":
        return torch.rand(len(x), generator=g, device=x.device)
    depth = torch.full((len(x),), d, device=x.device)
    out = []
    for i in range(0, len(x), chunk):
        part = [v[i:i + chunk] for v in (x, n, gx, gn)]
        if kind in ("hand", "hand2"):
            out.append(-distances(*part)[kind == "hand2"])
        else:
            with amp(x.device):
                out.append(net(*encode(*part, depth[i:i + chunk])))
    return torch.cat(out) if out else torch.zeros(0, device=x.device)


# ---- exact endings: a few reversible steps back from the goal, or one affine map ----
def affine_words():
    table = {(1, 0): ()}
    for d in range(9):
        for (a, b), word in list(table.items()):
            if len(word) == d:
                for op in (2, 3, 4, 5, 7):
                    m = {4: 2, 5: 3, 7: -1}.get(op, 1)
                    table.setdefault((a * m, b * m + (op == 2) - (op == 3)), (*word, op))
    return table


class Endings:
    def __init__(self, device):
        words = affine_words()
        keys = sorted(((a << 20) + b, w) for (a, b), w in words.items())
        self.keys = torch.tensor([k for k, _ in keys], device=device)
        self.words = [w for _, w in keys]
        self.hash = Hash(device)

    @torch.no_grad()
    def table(self, gx, gn, depth=6, cap=13000):
        """States that reach each goal by reversible steps, at most `cap` expansions a level and task."""
        T, dev = len(gx), gx.device
        task = torch.arange(T, device=dev)
        x, n = gx, gn
        keys, parent, op = [self.hash(x, n, task)], [torch.full((T,), -1, device=dev)], [torch.full((T,), -1, device=dev)]
        ids, start = torch.arange(T, device=dev), T
        for _ in range(depth):
            order = torch.argsort(task, stable=True)
            rank = torch.arange(len(task), device=dev) - torch.searchsorted(task[order].contiguous(), task[order].contiguous())
            use = order[rank < cap]
            x, n, task, ids = x[use], n[use], task[use], ids[use]
            parts = []
            for k in UNDO:
                a, b, ok = back(k, x, n)
                i = ok.all(-1).nonzero().squeeze(-1)
                parts.append((a[i], b[i], task[i], ids[i], torch.full_like(i, k)))
            x, n, task, up, how = (torch.cat(p) for p in zip(*parts))
            key = self.hash(x, n, task)
            i = first_of(key, torch.cat(keys))
            x, n, task = x[i], n[i], task[i]
            ids = torch.arange(start, start + len(i), device=dev)
            start += len(i)
            keys.append(key[i])
            parent.append(up[i])
            op.append(how[i])
        key = torch.cat(keys)
        order = torch.argsort(key)
        return {"key": key[order], "id": order, "parent": torch.cat(parent).tolist(), "op": torch.cat(op).tolist()}

    @torch.no_grad()
    def find(self, table, key, x, n, gx, gn):
        """For each state, the operations that finish it, where one of the two tables knows them: {index: tail}."""
        at = torch.searchsorted(table["key"], key).clamp(max=len(table["key"]) - 1)
        out = {}
        hit = (table["key"][at] == key).nonzero().squeeze(-1)
        for i, node in zip(hit.tolist(), table["id"][at[hit]].tolist()):
            tail = []
            while table["parent"][node] >= 0:
                tail.append(table["op"][node])
                node = table["parent"][node]
            out[i] = tail
        i = (n == gn).all(-1).nonzero().squeeze(-1)
        if len(i):
            j = torch.arange(SIZE, device=x.device)
            on = (j < gn[i].unsqueeze(-1)).flatten(1)
            a, b = x[i].flatten(1), gx[i].flatten(1)
            p = on.long().argmax(-1, keepdim=True)
            x0, y0 = a.gather(1, p), b.gather(1, p)
            other = on & (a != x0)
            q = other.long().argmax(-1, keepdim=True)
            dx, dy = a.gather(1, q) - x0, b.gather(1, q) - y0
            some = other.any(-1) & (dy.remainder(torch.where(dx == 0, 1, dx)) == 0).squeeze(-1)
            slope = torch.div(dy, torch.where(dx == 0, 1, dx), rounding_mode="floor")
            shift = y0 - slope * x0
            fits = some & (slope != 0).squeeze(-1) & (slope.abs() <= 19683).squeeze(-1) & (shift.abs() <= 19683).squeeze(-1)
            fits &= ((slope * a + shift == b) | ~on).all(-1)
            k = ((slope << 20) + shift).squeeze(-1)
            at = torch.searchsorted(self.keys, k).clamp(max=len(self.keys) - 1)
            fits &= self.keys[at] == k
            for u in fits.nonzero().squeeze(-1).tolist():
                out.setdefault(int(i[u]), list(self.words[int(at[u])]))
        return out


def first_of(key, seen):
    """Indices of the first copy of every key that is not in `seen`."""
    order = torch.argsort(key, stable=True)
    s = key[order]
    first = torch.ones(len(s), dtype=torch.bool, device=key.device)
    first[1:] = s[1:] != s[:-1]
    i = order[first]
    return i[~torch.isin(key[i], seen)].sort().values


# ---- the beam ----
@torch.no_grad()
def beam(x, n, gx, gn, width, kind, net, g, ends, source=None, keep=False, visit=None, answers=0, tables=True):
    """Search T tasks at once. `source`: states of the hidden program, only to train on, to report, or (keep) for a ceiling."""
    T, dev = len(x), x.device
    task = torch.arange(T, device=dev)
    table = ends.table(gx, gn) if answers and tables else None
    path = torch.full((T, LEN), -1, dtype=torch.int8, device=dev)
    seen = ends.hash(x, n, task)
    truth = ends.hash(source[0], source[1], task[:, None]).flatten() if source else None
    held, found, done = torch.zeros(T, dtype=torch.long, device=dev), [[] for _ in range(T)], set()
    for d in range(1, LEN + 1):
        a, b, ok = expand(x, n)
        ok = ok.all(-1) & (b >= gn[task][:, None]).all(-1)
        i = ok.flatten().nonzero().squeeze(-1)
        a, b, owner = a.flatten(0, 1)[i], b.flatten(0, 1)[i], task[i // OPS]
        key = ends.hash(a, b, owner)
        f = first_of(key, seen)
        i, a, b, owner, key = i[f], a[f], b[f], owner[f], key[f]
        if not len(i):
            break
        hx, hn = gx[owner], gn[owner]
        if answers:
            for u, tail in sorted(ends.find(table, key, a, b, hx, hn).items()):
                t = int(owner[u])
                if d + len(tail) <= LEN and len(found[t]) < answers:
                    found[t].append(path[i[u] // OPS, :d - 1].tolist() + [int(i[u] % OPS)] + tail)
        if d == LEN:
            break
        s = score(kind, net, a, b, hx, hn, d, g)
        own = torch.isin(key, truth) if source else torch.zeros_like(key, dtype=torch.bool)
        if visit:
            visit(d, a, b, owner, s, own)
        rank = s + (1e6 * own if keep else 0)
        order = torch.argsort(rank, descending=True, stable=True)
        order = order[torch.argsort(owner[order], stable=True)]
        place = torch.arange(len(order), device=dev) - torch.searchsorted(owner[order].contiguous(), owner[order].contiguous())
        k = order[place < width]
        held[owner[k][own[k]]] = d
        up = i[k] // OPS
        path = path[up]
        path[:, d - 1] = (i[k] % OPS).to(torch.int8)
        x, n, task = a[k], b[k], owner[k]
        seen = torch.cat([seen, key[k]])
    return found, held


# ---- pre-training and post-training: the right state against rivals from the same beam ----
class Lists:
    def __init__(self, gx, gn, g, rivals=48, repeats=2):
        self.gx, self.gn, self.g, self.k, self.repeats, self.rows = gx, gn, g, rivals, repeats, []

    def __call__(self, d, x, n, owner, s, own):
        T, dev = len(self.gx), x.device
        for _ in range(self.repeats):
            noise = torch.rand(len(x), generator=self.g, device=dev)
            right = self.best(owner, torch.where(own, noise, -1.0), T, 1)
            order = torch.argsort(s, descending=True, stable=True)
            order = order[torch.argsort(owner[order], stable=True)]
            size = torch.bincount(owner, minlength=T)
            start = torch.cumsum(size, 0) - size
            at = torch.empty_like(order)
            at[order] = torch.arange(len(order), device=dev) - start[owner[order]]
            top = at < size[owner] // 8 + self.k // 2
            hard = self.best(owner, torch.where(top & ~own, noise, -1.0), T, self.k // 2)
            easy = self.best(owner, torch.where(~own, torch.rand_like(noise), -1.0), T, self.k // 2)
            good = (right >= 0).all(-1) & (hard >= 0).all(-1) & (easy >= 0).all(-1)
            i = torch.cat([right, hard, easy], 1)[good]
            t = good.nonzero().squeeze(-1)
            self.rows.append((x[i].to(torch.int32), n[i].to(torch.int8), t, torch.full_like(t, d)))

    @staticmethod
    def best(owner, value, T, k):
        """The k best-valued candidates of every task, -1 where there are too few (values below 0 do not count)."""
        order = torch.argsort(value, descending=True, stable=True)
        order = order[torch.argsort(owner[order], stable=True)]
        o = owner[order].contiguous()
        place = torch.arange(len(o), device=o.device) - torch.searchsorted(o, o)
        use = (place < k) & (value[order] >= 0)
        out = torch.full((T, k), -1, device=o.device)
        out[o[use], place[use]] = order[use]
        return out


def learn_lists(net, opt, scaler, lists, g, batch=192, clip=1.0):
    x, n, t, d = (torch.cat(p) for p in zip(*lists.rows))
    order, total, steps = torch.randperm(len(t), generator=g, device=t.device), 0.0, 0
    for i in order.split(batch):
        C, K = x[i].shape[:2]
        gx, gn = lists.gx[t[i]][:, None].expand(C, K, ROWS, SIZE), lists.gn[t[i]][:, None].expand(C, K, ROWS)
        e = encode(x[i].long().flatten(0, 1), n[i].long().flatten(0, 1), gx.flatten(0, 1), gn.flatten(0, 1), d[i].repeat_interleave(K))
        with amp(x.device):
            s = net(*e).view(C, K)
        loss = F.cross_entropy(s, torch.zeros(C, dtype=torch.long, device=x.device))
        step(net, opt, scaler, loss, clip)
        total, steps = total + loss.item(), steps + 1
    return total / max(1, steps)


def step(net, opt, scaler, loss, clip):
    opt.zero_grad(set_to_none=True)
    scaler.scale(loss).backward()
    scaler.unscale_(opt)
    nn.utils.clip_grad_norm_(net.parameters(), clip)
    scaler.step(opt)
    scaler.update()


# ---- reinforcement learning: group-relative policy gradient (GRPO style) ----
class Curriculum:
    def __init__(self, left=6):
        self.left, self.won, self.tried, self.fits, self.wrong, self.mixed, self.groups = left, 0, 0, 0, 0, 0, 0


def reinforce(net, opt, scaler, ends, cur, pool, g, device, groups=24, k=32, hidden=16, clip=0.3, batch=1024):
    """Sample whole programs from the model; reward 1 only when all visible and all hidden examples come out right."""
    prog, xs, ns = pool(groups)
    near = torch.randint(1, cur.left + 1, (groups,), generator=g, device=device)
    left = torch.where(torch.rand(groups, generator=g, device=device) < 0.5, near, cur.left)
    at = LEN - left
    row = torch.arange(groups, device=device)
    gx, gn = xs[:, -1], ns[:, -1]
    hx, hn = inputs((groups, hidden), g, device)
    ok = torch.ones(groups, dtype=torch.bool, device=device)
    begin = []
    for d in range(LEN):
        begin.append((hx, hn))
        hx, hn, good = apply_each(hx, hn, prog[:, d])
        ok &= good
        hx = hx * ok[:, None, None]
    wx, wn = hx, hn
    sx = torch.stack([b[0] for b in begin], 1)[row, at]
    sn = torch.stack([b[1] for b in begin], 1)[row, at]
    x = torch.cat([xs[row, at], sx], 1).repeat_interleave(k, 0)
    n = torch.cat([ns[row, at], sn], 1).repeat_interleave(k, 0)
    goalx, goaln = gx.repeat_interleave(k, 0), gn.repeat_interleave(k, 0)
    owner, depth = row.repeat_interleave(k), at.repeat_interleave(k)
    live = ok.repeat_interleave(k)
    table = ends.table(gx, gn, depth=3, cap=100)
    fit, reward, store = torch.zeros(len(x), dtype=torch.bool, device=device), torch.zeros(len(x), device=device), []
    while live.any():
        i = live.nonzero().squeeze(-1)
        vx, vn = x[i, :ROWS], n[i, :ROWS]
        a, b, good = expand(vx, vn)
        good = good.all(-1) & (b >= goaln[i][:, None]).all(-1) & ~((a == vx[:, None]).all((-1, -2)) & (b == vn[:, None]).all(-1))
        some = good.any(-1)
        live[i[~some]] = False
        i, a, b, good = i[some], a[some], b[some], good[some]
        if not len(i):
            break
        c = good.flatten().nonzero().squeeze(-1)
        who = i[c // OPS]
        s = torch.full((len(i) * OPS,), -torch.inf, device=device)
        with torch.no_grad(), amp(device):
            fx = a.flatten(0, 1)[c]
            fn = b.flatten(0, 1)[c]
            s[c] = net(*encode(fx, fn, goalx[who], goaln[who], depth[who] + 1))
        op = torch.multinomial(s.view(-1, OPS).softmax(-1), 1, generator=g).squeeze(-1)
        store.append((a.to(torch.int32), b.to(torch.int8), good, i, depth[i] + 1, op))
        nx, nn_, fine = apply_each(x[i], n[i], op)
        x[i], n[i] = nx * fine[:, None, None], nn_
        depth[i] += 1
        live[i[~fine]] = False
        key = ends.hash(nx[:, :ROWS], nn_[:, :ROWS], owner[i])
        hits = ends.find(table, key, nx[:, :ROWS], nn_[:, :ROWS], goalx[i], goaln[i])
        hits = {u: tail for u, tail in hits.items() if int(depth[i[u]]) + len(tail) <= LEN and bool(fine[u])}
        if hits:
            u = torch.tensor(list(hits), device=device)
            rx, rn, r = replay(nx[u], nn_[u], list(hits.values()))
            w = i[u]
            vis = r & (rx[:, :ROWS] == goalx[w]).all((-1, -2)) & (rn[:, :ROWS] == goaln[w]).all(-1)
            hid = (rx[:, ROWS:] == wx[owner[w]]).all((-1, -2)) & (rn[:, ROWS:] == wn[owner[w]]).all(-1)
            fit[w[vis]] = True
            reward[w[vis & hid]] = 1.0
            live[w[vis]] = False
        live &= depth < LEN
    r = reward.view(groups, k)
    mean = r.mean(1, keepdim=True)
    adv = ((r - mean) / (r.std(1, unbiased=False, keepdim=True) + 1e-3)).flatten()
    full = left == cur.left
    cur.groups += groups
    cur.mixed += int(((mean > 0) & (mean < 1)).sum())
    cur.fits += int(fit.sum())
    cur.wrong += int((fit & (reward == 0)).sum())
    cur.won += int((full & (mean.squeeze(1) > 0)).sum())
    cur.tried += int(full.sum())
    if cur.tried >= 200:
        if cur.won > 0.6 * cur.tried and cur.left < LEN:
            cur.left += 1
        cur.won = cur.tried = 0
    if not store:
        return
    a, b, good, i, d, op = (torch.cat(p) for p in zip(*store))
    use = (adv[i] != 0).nonzero().squeeze(-1)
    for part in use[torch.randperm(len(use), generator=g, device=device)].split(batch):
        c = good[part].flatten().nonzero().squeeze(-1)
        who = i[part][c // OPS]
        e = encode(a[part].flatten(0, 1)[c].long(), b[part].flatten(0, 1)[c].long(), goalx[who], goaln[who], d[part][c // OPS])
        with amp(device):
            v = net(*e)
        s = torch.full((len(part) * OPS,), -1e4, device=device).index_put((c,), v)
        logp = s.view(-1, OPS).log_softmax(-1).gather(1, op[part][:, None]).squeeze(1)
        step(net, opt, scaler, -(adv[i[part]] * logp).mean(), clip)


# ---- choosing among several programs that all fit the five examples ----
class Chooser(nn.Module):
    def __init__(self, h=128):
        super().__init__()
        self.op, self.at, self.state = nn.Embedding(OPS + 1, h), nn.Embedding(LEN, h), nn.Linear(2 * FE, h)
        self.body = nn.TransformerEncoder(nn.TransformerEncoderLayer(h, 4, 2 * h, 0.0, batch_first=True, norm_first=True), 3,
                                          enable_nested_tensor=False)
        self.o = nn.Linear(h, 1)

    def forward(self, ops, states):
        mask = ops == OPS
        v = self.op(ops) + self.at.weight[: ops.shape[1]] + self.state(states)
        v = self.body(v, src_key_padding_mask=mask)
        live = (~mask).unsqueeze(-1)
        return self.o((v * live).sum(1) / live.sum(1)).squeeze(-1).float()


@torch.no_grad()
def describe(programs, x, n, gx, gn):
    """What the chooser sees: each operation, and a summary of the state after it against the goal."""
    ops = torch.tensor([p + [OPS] * (LEN - len(p)) for p in programs], device=x.device)
    B, out = len(programs), []
    x, n = x.expand(B, ROWS, SIZE), n.expand(B, ROWS)
    gx, gn = gx.expand(B, ROWS, SIZE), gn.expand(B, ROWS)
    for d in range(LEN):
        x, n, _ = apply_each(x, n, torch.where(ops[:, d] < OPS, ops[:, d], -1))
        e, _ = encode(x, n, gx, gn, torch.full((B,), d + 1, device=x.device))
        out.append(torch.cat([e.mean(1), e.amax(1)], -1))
    return ops, torch.stack(out, 1)


def verdicts(programs, prog, g, device, count=64):
    """Which programs agree with the source program on fresh inputs."""
    hx, hn = inputs((1, count), g, device)
    wx, wn, ok = replay(hx, hn, [prog])
    if not bool(ok[0]):
        return None
    B = len(programs)
    rx, rn, good = replay(hx.expand(B, count, SIZE), hn.expand(B, count), programs)
    return good & (rx == wx).all((-1, -2)) & (rn == wn).all(-1)


def chooser_turn(net, model, opt, ends, pool, g, device, width, tasks, log):
    prog, xs, ns = pool(tasks)
    found, _ = beam(xs[:, 0], ns[:, 0], xs[:, -1], ns[:, -1], width, "model", net, g, ends, (xs[:, 1:], ns[:, 1:]), True, None, 48)
    opt.zero_grad(set_to_none=True)
    used = 0
    for t, ps in enumerate(found):
        v = verdicts(ps, prog[t].tolist(), g, device) if len(ps) > 1 else None
        if v is None or not v.any() or v.all():
            continue
        s = model(*describe(ps, xs[t, :1], ns[t, :1], xs[t, -1:], ns[t, -1:]))
        loss = torch.logsumexp(s, 0) - torch.logsumexp(s[v], 0)
        loss.backward()
        used += 1
        log.append((bool(v[0]), bool(v[s.argmax()])))
    if used:
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()


def train_chooser(net, seconds, ends, g, device, width=256, tasks=16):
    model = Chooser().to(device)
    opt, start, log = torch.optim.AdamW(model.parameters(), 5e-4, weight_decay=0.01), time.time(), []
    pool = Pool(g, device)
    while time.time() - start < seconds:
        chooser_turn(net, model, opt, ends, pool, g, device, width, tasks, log)
    last = log[-max(1, len(log) // 4):]
    return model, {"groups": len(log), "first_right": sum(a for a, _ in last) / max(1, len(last)),
                   "chosen_right": sum(b for _, b in last) / max(1, len(last)), "last": len(last)}


# ---- one training phase ----
def list_turn(net, opt, scaler, stage, turn, pool, g, ends, tasks, width):
    _, xs, ns = pool(tasks)
    kind = ("random", "hand", "random", "hand2")[turn % 4] if stage == "pre" else ("hand" if turn % 8 == 7 else "model")
    lists = Lists(xs[:, -1], ns[:, -1], g)
    beam(xs[:, 0], ns[:, 0], xs[:, -1], ns[:, -1], width, kind, net, g, ends, (xs[:, 1:], ns[:, 1:]), True, lists)
    return learn_lists(net, opt, scaler, lists, g)


def phase(net, stage, seconds, seed, device, ends, lr=1e-3, tasks=144, width=64, say=print):
    """stage: pre (rivals from untrained beams), post (rivals from the model's own beams), rl (post, with half the time on rewards)."""
    g = torch.Generator(device).manual_seed(seed)
    pool, opt = Pool(g, device), torch.optim.AdamW(net.parameters(), lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler(device.type, enabled=device.type == "cuda")
    cur, start, spent, seen, note, losses = Curriculum(), time.time(), {"lists": 0.0, "rl": 0.0}, 0, time.time(), []
    turn = 0
    while time.time() - start < seconds:
        p = (time.time() - start) / seconds
        for group in opt.param_groups:
            group["lr"] = lr * (p / 0.02 if p < 0.02 else 0.51 + 0.49 * math.cos(math.pi * p))
        t0 = time.time()
        if stage == "rl" and spent["rl"] < spent["lists"]:
            reinforce(net, opt, scaler, ends, cur, pool, g, device)
            spent["rl"] += time.time() - t0
            continue
        losses.append(list_turn(net, opt, scaler, stage, turn, pool, g, ends, tasks, width))
        seen, turn = seen + tasks, turn + 1
        spent["lists"] += time.time() - t0
        if time.time() - note > seconds / 8:
            note = time.time()
            extra = f"; RL groups {cur.groups}, mixed {cur.mixed}, steps left {cur.left}, fits {cur.fits} of which wrong {cur.wrong}" if stage == "rl" else ""
            say(f"  {stage} {note - start:5.0f}s programs {seen} loss {sum(losses[-12:]) / len(losses[-12:]):.3f}{extra}", flush=True)
    return {"stage": stage, "seconds": round(time.time() - start), "programs": seen, "loss": sum(losses[-12:]) / max(1, len(losses[-12:])),
            "rl": vars(cur) if stage == "rl" else None, "spent": {k: round(v) for k, v in spent.items()}}


# ---- test ----
def to_tensors(rows, device):
    n = torch.tensor([[len(v) for v in r] for r in rows], device=device)
    x = torch.tensor([[v + [0] * (SIZE - len(v)) for v in r] for r in rows], device=device)
    return x, n


def solve(tasks, kind, net, width, device, ends, at_once=4, answers=200, keep=False, seed=5):
    """Answers for project tasks (dicts with ins, outs, hidden.prog). The source is used for the 'levels held' report only."""
    g, out, start = torch.Generator(device).manual_seed(seed), [], time.time()
    for i in range(0, len(tasks), at_once):
        part = tasks[i:i + at_once]
        x, n = to_tensors([t["ins"] for t in part], device)
        gx, gn = to_tensors([t["outs"] for t in part], device)
        xs, ns = [], []
        for d in range(1, LEN + 1):
            a, b, _ = replay(x, n, [list(t["hidden"]["prog"][:d]) for t in part])
            xs.append(a)
            ns.append(b)
        found, held = beam(x, n, gx, gn, width, kind, net, g, ends, (torch.stack(xs, 1), torch.stack(ns, 1)), keep, None, answers)
        for t, (ps, h) in enumerate(zip(found, held.tolist())):
            if ps:                                     # replay every proposal on the visible examples
                a, b, ok = replay(x[t].expand(len(ps), ROWS, SIZE), n[t].expand(len(ps), ROWS), ps)
                ok &= (a == gx[t]).all((-1, -2)) & (b == gn[t]).all(-1)
                ps = [p for p, good in zip(ps, ok.tolist()) if good]
            out.append({"answers": ps, "held": h})
    return out, time.time() - start


def choose(model, tasks, rows, device):
    picks = []
    with torch.no_grad():
        for t, r in zip(tasks, rows):
            if len(r["answers"]) < 2:
                picks.append(0 if r["answers"] else None)
                continue
            x, n = to_tensors([t["ins"]], device)
            gx, gn = to_tensors([t["outs"]], device)
            picks.append(int(model(*describe(r["answers"], x, n, gx, gn)).argmax()))
    return picks


def put(path, write):
    """Write beside the target, then rename, so a lost runtime never leaves half a file."""
    part = path.with_suffix(".part")
    write(part)
    part.replace(path)


def train(folder, seeds, pre, post, choose_seconds, device, h=192, say=print):
    """For every seed: pre-train once, then two arms from the same weights with the same time. Finished parts are kept."""
    folder.mkdir(parents=True, exist_ok=True)
    ends = Endings(device)
    log = json.loads((folder / "train.json").read_text()) if (folder / "train.json").exists() else {}
    for seed in seeds:
        for stage, seconds in (("pre", pre), ("post", post), ("rl", post)):
            name = f"{stage}-{seed}"
            if (folder / f"{name}.pt").exists():
                continue
            torch.manual_seed(seed)
            net = Ranker(h).to(device)
            if stage != "pre":
                net.load_state_dict(torch.load(folder / f"pre-{seed}.pt", map_location=device, weights_only=True))
            say(f"{name}: {seconds}s", flush=True)
            log[name] = phase(net, stage, seconds, seed * 10 + ("pre", "post", "rl").index(stage), device, ends, 1e-3 if stage == "pre" else 5e-4, say=say)
            put(folder / f"{name}.pt", lambda f: torch.save(net.state_dict(), f))
            put(folder / "train.json", lambda f: f.write_text(json.dumps(log)))
    if not (folder / "chooser.pt").exists():
        net = Ranker(h).to(device)
        net.load_state_dict(torch.load(folder / f"post-{seeds[0]}.pt", map_location=device, weights_only=True))
        torch.manual_seed(77)
        model, log["chooser"] = train_chooser(net, choose_seconds, ends, torch.Generator(device).manual_seed(77), device)
        say("chooser", log["chooser"], flush=True)
        put(folder / "chooser.pt", lambda f: torch.save(model.state_dict(), f))
        put(folder / "train.json", lambda f: f.write_text(json.dumps(log)))
    return log


def pick_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--pre", type=int, default=1500, help="seconds of pre-training per seed")
    parser.add_argument("--post", type=int, default=1200, help="seconds for each of the two later arms")
    parser.add_argument("--choose", type=int, default=600)
    args = parser.parse_args()
    train(args.folder, args.seeds, args.pre, args.post, args.choose, pick_device())
