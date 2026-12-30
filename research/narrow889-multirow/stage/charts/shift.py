"""Translate nonzero support indices in the 889Q decoder's cyclic domain."""
import argparse
import json
import mmap
from pathlib import Path
import struct
import numpy as np
from build_frob_final import D, M, N, MULTIROW, lin_ops, mul, sha


def schedules(shift):
    if not 0 < shift < M:
        raise ValueError("shift must be a nonzero residue modulo 4095")
    factor = 1
    for _ in range(shift):
        factor = mul(factor, 2)
    scalar = 1
    for i in range(N):
        scalar = mul(scalar, factor)
        cols = [mul(scalar, 1 << j) for j in range(D)]
        gates = lin_ops(cols)
        for j in range(D):
            v = 1 << j
            for u, t in gates:
                v ^= ((v >> u) & 1) << t
            if v != mul(scalar, 1 << j):
                raise ValueError("syndrome map")
        yield cols, gates


def build(src, dst, shift):
    """S_i maps to alpha^((i+1) shift) S_i. Relabel every mask read and write."""
    if sha(src) != MULTIROW:
        raise ValueError("wrong 889Q input")
    with src.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        nq, nb, nreg = struct.unpack_from('<3I', raw, 20)
        regs = {}
        pos = 104
        for _ in range(nreg):
            tag, size, length, width = struct.unpack_from('<QQII', raw, pos)
            if tag or width != D or size != 8 + length + 4*D:
                raise ValueError("register format")
            name = raw[pos+24:pos+24+length].decode()
            regs[name] = [x & 0x7fffffff for x in struct.unpack_from('<12I', raw, pos+24+length)]
            pos += 16 + size
        gates = []
        for i, (_, ops) in enumerate(schedules(shift)):
            q = regs[f'S{i}']
            gates.extend((q[x], q[y]) for x, y in ops)
        perm = np.arange(nb, dtype='<u4')
        for j in range(M):
            perm[regs[f'E{(j+shift)%M}']] = regs[f'E{j}']
        if not np.array_equal(np.sort(perm), np.arange(nb)):
            raise ValueError("mask mapping")
        n = len(gates)
        hdr = bytearray(raw[:104])
        for offset in (32, 48):
            total, = struct.unpack_from('<Q', hdr, offset)
            struct.pack_into('<Q', hdr, offset, total + 2*n)
        with dst.open("xb") as out:
            out.write(hdr)
            out.write(raw[104:pos])
            while pos < len(raw):
                section, size = struct.unpack_from('<QQ', raw, pos)
                pos += 16
                pre = post = b''
                if section == 1:
                    pre = post = bytes([33])*n
                if section in (5, 6):
                    col = np.array([g[section-5] for g in gates], dtype='<u4')
                    pre, post = col.tobytes(), col[::-1].tobytes()
                out.write(struct.pack('<QQ', section, size + len(pre) + len(post)))
                out.write(pre)
                for off in range(pos, pos+size, 1 << 22):
                    block = raw[off:min(off+(1 << 22), pos+size)]
                    if section in (8, 9):
                        block = perm[np.frombuffer(block, dtype='<u4')].tobytes()
                    out.write(block)
                out.write(post)
                pos += size
    return dict(shift=shift, added_cx=2*n, qubits=nq, source=MULTIROW, candidate=sha(dst))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("dst", type=Path)
    p.add_argument("shift", type=int)
    print(json.dumps(build(**vars(p.parse_args())), indent=2))
