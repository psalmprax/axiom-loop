"""NEXUS-QOS guest COM2 to local supervised Rust service; no external endpoint.

The guest does not trust this adapter: it independently verifies parity or the
entire bounded GHZ40 receipt. CRC is framing only, not authentication.
"""
from pathlib import Path
import argparse
import json
import os
import signal
import socket
import struct
import subprocess
import time
import zlib

FRAME = struct.Struct("<4sBBBBQQQQQQII")
MAX64 = (1 << 64) - 1
PARITY, GHZ = 1, 2
MAX_RESYNC_BYTES = 256
FRAME_DEADLINE = 120


def encode(kind, op, seq, n, arg, result=0, hash_=0, status=0):
    p = FRAME.pack(b"NQBR", 1, kind, op, 0, seq, n, arg, result, hash_, 0, status, 0)
    return p[:60] + struct.pack("<I", zlib.crc32(p[:60]))


def decode(data):
    if len(data) != FRAME.size:
        raise ValueError("frame length")
    magic,version,kind,op,reserved,seq,n,arg,count,hash_,zero,status,crc = FRAME.unpack(data)
    if (magic,version,kind,reserved,zero,count,hash_,status) != (b"NQBR",1,1,0,0,0,0,0):
        raise ValueError("invalid request frame")
    if crc != zlib.crc32(data[:60]) or not seq:
        raise ValueError("CRC/sequence")
    if (op == PARITY and 2 <= n <= 100_000_000) or (op == GHZ and 2 <= n <= 250_000 and arg == 42):
        return op,seq,n,arg
    raise ValueError("unsupported operation")


def unique_json(s):
    def pairs(xs):
        res = {}
        for k,v in xs:
            if k in res:
                raise ValueError("duplicate receipt key")
            res[k] = v
        return res
    return json.loads(s, object_pairs_hook=pairs)


def integer(r, k, lo=0, hi=MAX64):
    value=r[k]
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"receipt {k}")
    return value


def run_worker(command, timeout=5):
    """Own a separate POSIX process group and reap it on worker timeout.

    The guest cannot supply command paths. Rust workers inherit this group;
    killing only the coordinator would leave its loopback children alive.
    """
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          text=True,start_new_session=True)
    try:
        stdout,stderr=proc.communicate(timeout=timeout)
    except BaseException:
        try:
            os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            # Defensive finite drain if a descendant escaped the trusted group.
            if proc.stdout is not None:proc.stdout.close()
            if proc.stderr is not None:proc.stderr.close()
            if proc.poll() is None:proc.kill()
            proc.wait(timeout=2)
        raise
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode,command,stdout,stderr)
    return stdout


def dispatch(binary, checkpoint_root, data, *, fault="none"):
    op,seq,n,arg=decode(data)
    workers=min(4,n)
    # No guest-supplied path, executable, shell, arguments beyond numeric schema,
    # network address, or data read from host. Distinct immutable checkpoints.
    checkpoint=checkpoint_root / f"op{op}-{n}-{arg}-{workers}"
    command=[str(binary.resolve()),"run" if op==PARITY else "ghz","--n",str(n),
             "--workers",str(workers),"--shards",str(workers),"--checkpoint",str(checkpoint)]
    if op==PARITY:
        command += ["--mask",str(arg)]
    if fault != "none":
        command += ["--fault-first",fault]
    r=unique_json(run_worker(command,timeout=5))
    if (integer(r,"workers"),integer(r,"shards")) != (workers,workers):
        raise ValueError("worker partition mismatch")
    if integer(r,"fresh",0,workers)+integer(r,"reused",0,workers)!=workers:
        raise ValueError("worker receipt incomplete")
    if op==PARITY:
        if r["scope"]!="host_loopback_classical_parity" or integer(r,"n")!=n or integer(r,"mask")!=arg:
            raise ValueError("parity receipt mismatch")
        count=integer(r,"count",0,n); h=0
    else:
        if r["scope"]!="GHZ40_abi2_seed42_host_structured_stream" or r["backend"]!="loopback_tcp" or integer(r,"preparations")!=n or integer(r,"logical_slots")!=n*40 or integer(r,"verified_shards")!=workers:
            raise ValueError("structured receipt mismatch")
        count=integer(r,"one",0,n)
        if integer(r,"zero",0,n)+count!=n:
            raise ValueError("receipt count mismatch")
        hstr=r["serial_fnv64"]
        if type(hstr) is not str or not hstr.isascii() or not hstr.isdecimal() or len(hstr)>20:
            raise ValueError("hash encoding")
        h=int(hstr)
        if h>MAX64:
            raise ValueError("hash overflow")
    return encode(2,op,seq,n,arg,count,h),r


def exact_read(sock,n):
    b=bytearray()
    while len(b)<n:
        part=sock.recv(n-len(b))
        if not part:
            if not b:
                return None
            raise ValueError("short frame")
        b.extend(part)
    return bytes(b)


def read_request(sock, *, timeout=FRAME_DEADLINE):
    """Bounded sliding resync after a partial earlier UART TX.

    Accept only a complete decode-valid request. The caller separately
    rejects nonmonotone sequence numbers. No unbounded byte search;
    the absolute deadline is not renewed by fragmented traffic.
    """
    end=time.monotonic()+timeout
    b=bytearray();discarded=0
    while True:
        while len(b)<FRAME.size:
            remaining=end-time.monotonic()
            if remaining<=0:raise TimeoutError("request frame deadline")
            sock.settimeout(remaining)
            part=sock.recv(FRAME.size-len(b))
            if not part:
                if not b and not discarded:return None
                raise ValueError("short resynchronized request")
            b.extend(part)
        try:
            decode(b)
            return bytes(b)
        except ValueError:
            if discarded>=MAX_RESYNC_BYTES:raise ValueError("request resync budget")
            del b[0];discarded+=1


def connect(path, timeout=15):
    end=time.monotonic()+timeout
    while True:
        s=socket.socket(socket.AF_UNIX)
        try:
            remaining=end-time.monotonic()
            if remaining<=0:raise TimeoutError("connection deadline")
            s.settimeout(remaining)
            s.connect(str(path));return s
        except (FileNotFoundError,ConnectionRefusedError,TimeoutError):
            s.close()
            if time.monotonic()>=end:
                raise
            time.sleep(.1)


def serve(sock,binary,checkpoint_root, *, max_requests=32,log=None):
    """Serve one explicitly selected local Unix path. Bound calls per launch."""
    checkpoint_root.mkdir(parents=True,exist_ok=True)
    sock.settimeout(120)
    last_seq=0
    for _ in range(max_requests):
        request=read_request(sock)
        if request is None:
            return
        # Bounded recovery yields only valid frames; stale requests refuse.
        op,seq,n,arg=decode(request)
        if seq<=last_seq:
            raise ValueError("nonmonotone request in this session")
        last_seq=seq
        try:
            response,receipt=dispatch(binary,checkpoint_root,request)
            if log is not None:
                log.write(json.dumps({"op":op,"seq":seq,"receipt":receipt})+"\n");log.flush()
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
            response=encode(2,op,seq,n,arg,status=1)
            if log is not None:
                log.write(json.dumps({"op":op,"seq":seq,"refused":type(e).__name__})+"\n");log.flush()
        sock.sendall(response)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--socket",type=Path,required=True)
    p.add_argument("--worker",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--log",type=Path,required=True)
    p.add_argument("--max-requests",type=int,default=32,choices=range(1,257))
    args=p.parse_args()
    with connect(args.socket) as s, args.log.open("x",encoding="utf-8") as log:
        serve(s,args.worker,args.checkpoint,max_requests=args.max_requests,log=log)
