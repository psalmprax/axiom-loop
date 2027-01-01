"""Independent exact guest-code oracle for native sparse kind 5.

Maps the actual linked, freestanding user.bin in a fresh Linux x86-64 process
at its link address. The same bytes used in the UEFI image execute through
nx_step and nx_sparse_distribution. This is native machine-code verification,
not a guest boot or VMware test; the firmware ring-3 acceptance tests are
separate. No simulator package or floating-point gate oracle is required.
"""
import ctypes as C
from decimal import Decimal, localcontext
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

BASE = 0x4000000000
GRID = 1 << 32
MASK = (1 << 64) - 1
MAX_SUPPORT = 32
OPS = ('H', 'X', 'Y', 'Z', 'S', 'SDG', 'T', 'TDG', 'CX', 'CZ', 'SWAP', 'CCX', 'CCZ')
ZERO = (F(0),) * 4
ONE = (F(1), F(0), F(0), F(0))
I = (F(0), F(0), F(1), F(0))
NEG = tuple(-x for x in ONE)
NI = tuple(-x for x in I)
ROOT_HALF = (F(0), F(1, 2), F(0), F(0))
NEG_ROOT_HALF = tuple(-x for x in ROOT_HALF)
T_PHASE = (F(0), F(1, 2), F(0), F(1, 2))
TD_PHASE = (F(0), F(1, 2), F(0), F(-1, 2))


class Gate(C.Structure):
    _fields_ = [('op', C.c_uint8), ('a', C.c_uint8), ('b', C.c_uint8), ('c', C.c_uint8)]


class Prob(C.Structure):
    _fields_ = [('a', C.c_int64), ('b', C.c_int64)]


class Job(C.Structure):
    _fields_ = [(s, C.c_uint32) for s in ('abi', 'kind', 'width', 'ngates', 'exp', 'outcomes', 'status', 'pad')] + [(s, C.c_uint64) for s in ('target', 'done', 'seed', 'rng', 'hash', 'cookie')] + [('gates', Gate * 64), ('probs', Prob * 32), ('counts', C.c_uint64 * 32)]


def add(x, y):
    return tuple(a + b for a, b in zip(x, y))


def mul_real(x, y):
    a, b = x
    c, d = y
    return a*c + 2*b*d, a*d + b*c


def mul(x, y):
    rr, ii = mul_real(x[:2], y[:2]), mul_real(x[2:], y[2:])
    ri, ir = mul_real(x[:2], y[2:]), mul_real(x[2:], y[:2])
    return rr[0]-ii[0], rr[1]-ii[1], ri[0]+ir[0], ri[1]+ir[1]


def column(op, index):
    # Explicit matrix columns independent of sparse update procedures.
    if op == 'H':
        return [(0, ROOT_HALF), (1, NEG_ROOT_HALF if index else ROOT_HALF)]
    if op == 'X':
        return [(1-index, ONE)]
    if op == 'Y':
        return [(1-index, NI if index else I)]
    if op in ('Z', 'S', 'SDG', 'T', 'TDG'):
        return [(index, {'Z': NEG, 'S': I, 'SDG': NI, 'T': T_PHASE, 'TDG': TD_PHASE}[op] if index else ONE)]
    if op == 'CX':
        return [(index ^ (2 if index & 1 else 0), ONE)]
    if op == 'CZ':
        return [(index, NEG if index == 3 else ONE)]
    if op == 'SWAP':
        return [(((index & 1) << 1) | ((index & 2) >> 1), ONE)]
    if op == 'CCX':
        return [(index ^ (4 if index & 3 == 3 else 0), ONE)]
    if op == 'CCZ':
        return [(index, NEG if index == 7 else ONE)]
    raise ValueError(op)


def exact_dense(gates):
    """Dense exact arithmetic on the actually touched wires (at most five in holdouts)."""
    wires = sorted({q for _, *qs in gates for q in qs})
    assert len(wires) <= 5
    compressed = {q: i for i, q in enumerate(wires)}
    state = [ZERO] * (1 << len(wires))
    state[0] = ONE
    peak = 1
    for op, *qs in gates:
        bits = [1 << compressed[q] for q in qs]
        outside = ~sum(bits)
        nxt = [ZERO] * len(state)
        for k, v in enumerate(state):
            if v == ZERO:
                continue
            col = sum(int(bool(k & bit)) << j for j, bit in enumerate(bits))
            for row, amp in column(op, col):
                dst = (k & outside) | sum(bit for j, bit in enumerate(bits) if row >> j & 1)
                nxt[dst] = add(nxt[dst], mul(amp, v))
        state = nxt
        peak = max(peak, sum(v != ZERO for v in state))
    exact = {}
    for i, amp in enumerate(state):
        if amp == ZERO:
            continue
        label = sum(1 << wire for j, wire in enumerate(wires) if i >> j & 1)
        a, b, c, d = amp
        p = mul((a, b, c, d), (a, b, -c, -d))
        assert p[2:] == (0, 0)
        exact[label] = p[:2]
    assert sum(a for a, _ in exact.values()) == 1 and sum(b for _, b in exact.values()) == 0
    return exact, peak


def sign_real(a, b):
    # Exact rational comparisons in Q(sqrt(2)). No numerical tie occurs
    # except the rational zero case.
    if not a:
        return (b > 0) - (b < 0)
    if not b or (a > 0) == (b > 0):
        return (a > 0) - (a < 0)
    sq = a*a - 2*b*b
    return 0 if not sq else ((a > 0) - (a < 0)) if sq > 0 else ((b > 0) - (b < 0))


def sample_exact(exact, shots, seed):
    labels = sorted(exact)
    a = b = F(0)
    cut = []
    with localcontext() as ctx:
        ctx.prec = 100
        for label in labels:
            p, q = exact[label]
            a += p
            b += q
            guess = int((Decimal(a.numerator)/Decimal(a.denominator) +
                         Decimal(b.numerator)/Decimal(b.denominator)*Decimal(2).sqrt()) * GRID)
            # Independently certify the proposed finite-grid floor exactly.
            assert sign_real(a*GRID-guess, b*GRID) >= 0
            assert sign_real(a*GRID-guess-1, b*GRID) < 0
            cut.append(guess)
    counts = [0] * len(labels)
    x, h = seed, 14695981039346656037
    for _ in range(shots):
        x ^= x >> 12
        x ^= (x << 25) & MASK
        x ^= x >> 27
        out = next(i for i, limit in enumerate(cut) if ((x*2685821657736338717) & MASK) >> 32 < limit)
        counts[out] += 1
        h = ((h ^ labels[out]) * 1099511628211) & MASK
    return counts, h, x


class NativeImage:
    def __init__(self, elf, binary):
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise RuntimeError('exact-image oracle requires Linux x86_64')
        data = binary.read_bytes()
        assert 0 < len(data) <= 8*4096
        with tempfile.TemporaryDirectory() as td:
            clone = Path(td)/'user.bin'
            subprocess.run(['objcopy', '-O', 'binary', str(elf), str(clone)], check=True)
            assert clone.read_bytes() == data
        # All runtime code/data must be statically resolved; no writable loaded
        # image segment. The original boot maps the image read-only/executable.
        assert not subprocess.check_output(['nm', '-u', str(elf)], text=True).strip()
        assert 'There are no relocations' in subprocess.check_output(['readelf', '-rW', str(elf)], text=True)
        load = [s.split() for s in subprocess.check_output(['readelf', '-lW', str(elf)], text=True).splitlines() if s.strip().startswith('LOAD ')]
        assert len(load) == 1 and not any('W' in flag for flag in load[0][6:-1]) and int(load[0][2], 16) == BASE and int(load[0][4], 16) == len(data)
        symbols = {}
        for line in subprocess.check_output(['nm', '-n', str(elf)], text=True).splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[-1] in ('nx_step', 'nx_sparse_distribution'):
                symbols[parts[-1]] = int(parts[0], 16)
        assert set(symbols) == {'nx_step', 'nx_sparse_distribution'} and all(BASE <= a < BASE+len(data) for a in symbols.values())
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.size = len(data)
        self.length = (len(data)+4095) & ~4095
        self.libc = C.CDLL(None, use_errno=True)
        mmap = self.libc.mmap
        mmap.argtypes = [C.c_void_p, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_long]
        mmap.restype = C.c_void_p
        # MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE; never overwrite
        # another mapping. Write, then transition to RX, never simultaneous W+X.
        self.addr = mmap(BASE, self.length, 3, 0x100022, -1, 0)
        if self.addr == C.c_void_p(-1).value:
            raise OSError(C.get_errno(), 'cannot map freestanding image')
        if self.addr != BASE:
            self.close()
            raise RuntimeError('link address unavailable')
        C.memmove(self.addr, data, len(data))
        self.libc.mprotect.argtypes = [C.c_void_p, C.c_size_t, C.c_int]
        if self.libc.mprotect(self.addr, self.length, 5):
            self.close()
            raise OSError(C.get_errno(), 'cannot map image read-execute')
        self.step = C.CFUNCTYPE(C.c_int, C.POINTER(Job))(symbols['nx_step'])
        self.dist = C.CFUNCTYPE(C.c_int, C.c_uint32, C.c_uint32, C.POINTER(Gate), C.POINTER(Prob), C.POINTER(C.c_uint64), C.POINTER(C.c_uint32), C.POINTER(C.c_uint32))(symbols['nx_sparse_distribution'])

    def close(self):
        self.libc.munmap.argtypes = [C.c_void_p, C.c_size_t]
        self.libc.munmap(self.addr, self.length)


def job(width, gates, shots, seed, kind=5):
    j = Job(2, kind, width, len(gates), 0, 0, 0, 0, shots, 0, seed, seed, 14695981039346656037, 0)
    for i, (op, *qs) in enumerate(gates):
        j.gates[i] = Gate(OPS.index(op)+1, *qs)
    return j


def verify_case(native, width, gates, shots, seed):
    exact, peak = exact_dense(gates)
    j = job(width, gates, shots, seed)
    labels = (C.c_uint64 * 32)()
    probs = (Prob * 32)()
    exponent = C.c_uint32()
    outcomes = C.c_uint32()
    assert native.dist(width, j.ngates, j.gates, probs, labels, C.byref(exponent), C.byref(outcomes)) == 1
    got = {labels[i]: (F(probs[i].a, 1 << exponent.value), F(probs[i].b, 1 << exponent.value)) for i in range(outcomes.value)}
    assert list(got) == sorted(exact) and got == exact, (width, gates, got, exact)
    while j.done < j.target:
        old = j.done
        assert native.step(C.byref(j)) == 1 and 0 < j.done-old <= 4096
    counts, h, end = sample_exact(exact, shots, seed)
    assert j.exp == exponent.value and j.outcomes == outcomes.value
    assert list(j.counts)[:j.outcomes] == counts and j.status == 2 and j.hash == h and j.rng == end
    assert [(p.a, p.b) for p in list(j.probs)[:j.outcomes]] == [(p.a, p.b) for p in probs[:j.outcomes]]
    return {'width': width, 'peak_support': peak, 'outcomes': j.outcomes, 'shots': j.done, 'counts': counts, 'fnv64': j.hash, 'rng': j.rng, 'exponent': j.exp, 'labels': sorted(exact), 'probability_pairs': [[p.a,p.b] for p in probs[:j.outcomes]]}


def rejection(native, width, gates):
    j = job(width, gates, 1, 7)
    probs = (Prob * 32)(*[Prob(99, 99) for _ in range(32)])
    labels = (C.c_uint64 * 32)(*[123] * 32)
    exp, outcomes = C.c_uint32(77), C.c_uint32(77)
    before = bytes(probs), bytes(labels), exp.value, outcomes.value
    assert native.dist(width, j.ngates, j.gates, probs, labels, C.byref(exp), C.byref(outcomes)) == 0
    assert (bytes(probs),bytes(labels),exp.value,outcomes.value) == before
    assert native.step(C.byref(j)) == 0 and j.done == 0


def main(elf, binary, output):
    n = NativeImage(elf, binary)
    try:
        probe = verify_case(n, 64, [('X',5),('H',63),('T',63),('H',63),('CX',63,0),('H',11),('CZ',11,63),('H',11)], 4097, 123)
        assert probe['counts'] == [3519,578] and probe['labels'] == [32,0x8000000000000821] and probe['fnv64'] == 14042694340160001841 and probe['rng'] == 5493825898017273202
        rng = random.Random(20270101)
        results = []
        for index in range(160):
            width = (index % 4) + 2 if index < 80 else rng.randrange(6,65)
            touched = list(range(width)) if width <= 5 else sorted({0,width-1,*rng.sample(range(1,width-1),3)})
            gates = []
            for _ in range(15):
                op = rng.choice(OPS if len(touched) >= 3 else OPS[:-2])
                arity = 3 if op in ('CCX','CCZ') else 2 if op in ('CX','CZ','SWAP') else 1
                gates.append((op, *rng.sample(touched,arity)))
            results.append(verify_case(n,width,gates,37,index+1))
        # Cancellation at full support must be exact, no truncation/renormalization.
        results.append(verify_case(n,64,[('H',q) for q in (0,10,20,30,63)]+[('H',q) for q in (63,30,20,10,0)],37,211))
        reject_cases = [(64,[('H',q) for q in range(6)]),(1,[('H',0)]*21),(64,[('X',64)]),(64,[('CX',63,63)]),(65,[]),(0,[])]
        for width,gates in reject_cases:
            rejection(n,width,gates)
        # Original dense and recognized wide-template paths keep original label order.
        old = job(2,[('H',0),('CX',0,1)],37,7,kind=0)
        assert n.step(C.byref(old)) == 1 and old.outcomes == 4
        counts,h,end = sample_exact({0:(F(1,2),F(0)),1:(F(0),F(0)),2:(F(0),F(0)),3:(F(1,2),F(0))},37,7)
        assert list(old.counts)[:4] == counts and old.hash == h and old.rng == end
        wide = job(40,[('H',0),('T',0),('H',0)]+[('CX',0,i) for i in range(1,40)],37,42,kind=1)
        assert n.step(C.byref(wide)) == 1
        counts,h,end = sample_exact({0:(F(1,2),F(1,4)),(1<<40)-1:(F(1,2),F(-1,4))},37,42)
        assert list(wide.counts)[:2] == counts and wide.hash == h and wide.rng == end
        receipt = {'passed':True,'exact_guest_machine_code':True,'user_image_sha256':n.sha256,'user_image_bytes':n.size,'rx_only_statically_linked':True,'ring3_boot_tested_here':False,'vmware_tested':False,'physical_qpu':False,'random_circuits':160,'wide_random_circuits':80,'independent_exact_outcomes':sum(q['outcomes'] for q in results)+probe['outcomes'],'sample_shots':sum(q['shots'] for q in results)+probe['shots'],'maximum_observed_support':max(q['peak_support'] for q in results),'rejected_cases':len(reject_cases),'legacy_dense_and_template_regression':True,'probe':probe,'results_sha256':hashlib.sha256(json.dumps(results,sort_keys=True).encode()).hexdigest(),'scope':'64-bit sparse exact gate circuits, <=32 nonzero intermediate amplitudes, <=64 gates, <=20 H/T/TDG, compiler preset inputs only; no arbitrary V4 or physical quantum hardware claim'}
        output.write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt,indent=2))
    finally:
        n.close()


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
