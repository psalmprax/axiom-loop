"""Actual subprocess/TCP and immutable checkpoint replay smoke, stdlib-only."""
from pathlib import Path
import errno
import hashlib
import hmac
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
from nexus_distributed_client import run


def frame(key, session, kind=1, job=0, lo=0, hi=30, mask=53, count=0, end=0, hash_value=0):
    body = struct.pack(">4sBBH16sQQQQQQQ", b"NQDS",1,kind,0,session,job,lo,hi,mask,count,end,hash_value)
    return body+hmac.new(key,body,hashlib.sha256).digest()


def request(port, data, *, expect_no_reply=False):
    with socket.create_connection(("127.0.0.1",port),timeout=4) as s:
        s.settimeout(4)
        s.sendall(data)
        try:
            s.shutdown(socket.SHUT_WR)
        except OSError as e:
            # A malformed frame can make the worker close/reset before this
            # half-close. Only negative controls permit that exact race.
            if not expect_no_reply or e.errno not in (errno.ENOTCONN, errno.ECONNRESET):
                raise
        x=b""
        try:
            while y:=s.recv(1024):
                x+=y
        except OSError as e:
            if not expect_no_reply or e.errno not in (errno.ENOTCONN, errno.ECONNRESET):
                raise
        # Always preserve any received bytes, even after a reset: callers
        # asserting an empty response must reject partial or unexpected payloads.
        return x


def test_protocol(binary):
    key,session=bytes(range(32)),bytes(range(16))
    proc=subprocess.Popen([str(binary),"worker","none"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        proc.stdin.write(key+session);proc.stdin.flush();proc.stdin.close()
        port=int(proc.stdout.readline())
        good=frame(key,session)
        answer=request(port,good)
        assert answer==frame(key,session,kind=2,count=sum((i&53).bit_count()%2 for i in range(30)))
        corrupted=bytearray(good);corrupted[40]^=1
        for bad in (bytes(corrupted),frame(key,b"x"*16),frame(key,session,kind=2),
                    good+b"trailing",good[:-1],frame(key,session,job=1024),
                    frame(key,session,lo=30,hi=30),frame(key,session,hi=100_000_001),
                    frame(key,session,count=1),frame(b"X"*32,session)):
            assert request(port,bad,expect_no_reply=True)==b""
        assert request(port,good)==answer
        state=42; one=0; hv=14695981039346656037
        for i in range(30):
            state ^= state>>12
            state ^= (state<<25)&((1<<64)-1)
            state ^= state>>27
            bit=((state*2685821657736338717)&((1<<64)-1))>>32 >= 3665983897
            one += bit
            hv=((hv^(((1<<40)-1) if bit else 0))*1099511628211)&((1<<64)-1)
        assert request(port,frame(key,session,kind=3,mask=42))==frame(key,session,kind=4,mask=42,count=one,end=state,hash_value=hv)
        assert request(port,frame(key,session,kind=3,mask=41),expect_no_reply=True)==b""
        return {"actual_python_authenticated_frame_match":True,"malformed_frames_refused":11,"worker_survived_controls":True,"actual_python_ghz_frame_match":True}
    finally:
        proc.kill();proc.wait(timeout=5)


def main(binary: Path, output: Path):
    binary=binary.resolve()
    mac=subprocess.check_output([str(binary),"selftest"],text=True).strip()
    assert mac==hmac.new(bytes([0x0b])*32,b"Hi There",hashlib.sha256).hexdigest()
    results={"scope":"actual local host process/TCP integration; no native guest network or hardware quantum execution",
             "binary_sha256":hashlib.sha256(binary.read_bytes()).hexdigest(),"hmac_independent_python_match":True,
             "protocol":test_protocol(binary),"fault_runs":[],"benchmark_runs":[]}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        n=20003;mask=0x137
        truth=sum((i&mask).bit_count()%2 for i in range(n))
        for fault in ("none","corrupt","disconnect"):
            cp=d/fault
            r=run(binary,n,mask,3,12,cp,fault_first=fault)
            assert r["count"]==truth and r["fresh"]==12 and r["reused"]==0
            assert (r["worker_refusals"]>0)==(fault!="none")
            resumed=run(binary,n,mask,4,12,cp)
            assert resumed["fresh"]==0 and resumed["reused"]==12
            # Simulate one not-yet-completed shard in disposable fixture.
            (cp/"shard-0007.txt").unlink()
            partial=run(binary,n,mask,2,12,cp)
            assert partial["fresh"]==1 and partial["reused"]==11
            results["fault_runs"].append({"fault":fault,"first":r,"restart":resumed,"partial_restart":partial})
            try:
                run(binary,n+1,mask,3,12,cp)
            except subprocess.CalledProcessError:
                pass
            else:
                raise AssertionError("different workload reused checkpoint")
            target=cp/"shard-0000.txt"
            target.write_text("corrupted\n")
            try:
                run(binary,n,mask,3,12,cp)
            except subprocess.CalledProcessError:
                assert target.read_text()=="corrupted\n"
            else:
                raise AssertionError("corrupt checkpoint accepted")
        for size in (1_000_000,20_000_000,100_000_000):
            for i in range(3):
                cp=d/f"bench-{size}-{i}"
                a=run(binary,size,0x137,4,16,cp)
                b=run(binary,size,0x137,4,16,cp)
                assert a["count"]==b["count"]==size//2 and a["fresh"]==16 and b["reused"]==16
                results["benchmark_runs"].append({"fresh":a,"resumed":b})
    probe=json.loads(subprocess.check_output([str(binary),"probe"],text=True))
    assert not any(probe[k] for k in ("cuda_admitted","qpu_admitted","vmware_admitted"))
    results["capability_probe"]=probe
    results["all_fault_controls_passed"]=True
    output.write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps({k:v for k,v in results.items() if k not in ("fault_runs","benchmark_runs")},indent=2))
    for b in results["benchmark_runs"]:
        print(b["fresh"]["n"],"fresh ns",b["fresh"]["run_ns_including_spawn_network_checkpoint"],"serial ns",b["fresh"]["serial_equal_work_ns"],"resume ns",b["resumed"]["run_ns_including_spawn_network_checkpoint"])
if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
