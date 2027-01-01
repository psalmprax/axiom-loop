"""Independent native filesystem acceptance oracle. Uses temporary file disks only."""
from argparse import ArgumentParser
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import tempfile
from time import perf_counter
import zlib

SECTOR=512; FIRST=3; LAST=36; RECORD=1024
PREFIX=bytes((17*i+31)%256 for i in range(3*SECTOR))
SUFFIX=bytes((73*i+3)%256 for i in range(2*SECTOR))
BLANK=PREFIX+b"\0"*(34*SECTOR)+SUFFIX

def parse_bank(raw,bank):
    # Independent reference decoder; no code or Rust helpers imported.
    base=(FIRST+17*bank)*SECTOR; h=raw[base:base+SECTOR]; p=raw[base+SECTOR:base+17*SECTOR]
    if h[:8]!=b"NXFSv001": return None
    v,b,seq,n,crc,hcrc=struct.unpack_from("<IIQIII",h,8)
    if (v,b,n)!=(1,bank,8192) or not seq or (seq-1)%2!=bank: return None
    if zlib.crc32(p)!=crc or zlib.crc32(h[:32]+b"\0"*4+h[36:])!=hcrc or any(h[36:]): return None
    items={}; prev=b""; empty=False
    for start in range(0,len(p),RECORD):
        record=p[start:start+RECORD]; size=record[0]; n=struct.unpack_from("<H",record,2)[0]
        if size==0:
            if any(record):return None
            empty=True;continue
        name=record[4:4+size]
        if (empty or size>31 or n>960 or record[1] or name in (b".",b"..") or
            not all(chr(c).isascii() and (chr(c).isalnum() or c in b"._-") for c in name) or
            name<=prev or any(record[4+size:64]) or any(record[64+n:])): return None
        prev=name;items[b"/"+name]=record[64:64+n]
    return seq,items

def state(disk):
    raw=disk.read_bytes()
    assert raw[:FIRST*SECTOR]==PREFIX and raw[(LAST+1)*SECTOR:]==SUFFIX
    banks=[parse_bank(raw,b) for b in (0,1)]
    valid=[x for x in banks if x is not None]
    return max(valid,key=lambda x:x[0]) if valid else None

def main(executable):
    out={"scope":"native Rust file service on ordinary dedicated host file block region; no physical disk/power-failure claim",
         "source_sha256":hashlib.sha256((Path(__file__).parent.parent/"rust/filesystem.rs").read_bytes()).hexdigest()}
    calls=0
    def invoke(disk,*args,env=None,crashed=False):
        nonlocal calls
        calls+=1
        e=dict(os.environ);e.update(env or {})
        r=subprocess.run([str(executable),str(disk),*map(str,args)],env=e,text=True,capture_output=True,check=False)
        if crashed:
            assert r.returncode==91,(args,r.returncode,r.stdout,r.stderr)
            return
        assert r.returncode==0,(args,r.returncode,r.stdout,r.stderr)
        result=json.loads(r.stdout);assert result["range_fail"]==0
        # Always verify protected bytes, even after errors.
        raw=disk.read_bytes();assert raw[:FIRST*SECTOR]==PREFIX and raw[(LAST+1)*SECTOR:]==SUFFIX
        return result
    def check(disk,expected):
        current=state(disk);assert current is not None and current[1]==expected,(current,expected)
    start=perf_counter()
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        disk=folder/"primary.disk";disk.write_bytes(BLANK)
        assert invoke(disk,"mount")["rc"]==-2
        assert invoke(disk,"format")["rc"]==1;check(disk,{})
        before=disk.read_bytes()
        assert invoke(disk,"format")["rc"]==-3 and disk.read_bytes()==before
        invalid=["", "/", "a", "/.", "/..", "/a/b", "/a\\b", "/a b", "/a\t", "/ü", "/"+31*"a"+"z"]
        for path in invalid:
            r=invoke(disk,"create",path);assert r["rc"]==-1 and r["writes"]==0
        assert invoke(disk,"create","/"+31*"a")["rc"]==1
        assert invoke(disk,"write","/"+31*"a",(b"z"*960).hex())["rc"]==1
        assert invoke(disk,"write","/"+31*"a",(b"z"*961).hex())["rc"]==-1
        assert invoke(disk,"read","/"+31*"a",959)["rc"]==-8
        assert invoke(disk,"read","/"+31*"a")["hex"]==(b"z"*960).hex()
        assert invoke(disk,"delete","/"+31*"a")["rc"]==1;check(disk,{})
        # Fresh independent randomized admissions and exact raw-state comparison after every transaction.
        random_stats=[]; noop=0;writes=0
        for seed in [20270101,19770525]:
            expected={}
            for n in list(state(disk)[1]):assert invoke(disk,"delete",n.decode())["rc"]==1
            r=random.Random(seed)
            for i in range(240):
                name=("/f%02d"%r.randrange(12)).encode();target=("/f%02d"%r.randrange(12)).encode()
                action=r.choice(["create","write","read","delete","rename","list","same"])
                args=[name.decode()];old=copy.deepcopy(expected)
                if action=="create":
                    rc=-6 if name in expected else (-7 if len(expected)==8 else 1)
                    if rc==1:expected[name]=b""
                elif action in ("write","same"):
                    data=expected.get(name,b"") if action=="same" else r.randbytes(r.choice([0,1,7,512,960]))
                    action="write";args.append(data.hex())
                    rc=1 if name in expected else -5
                    if rc==1:expected[name]=data
                elif action=="read":rc=len(expected[name]) if name in expected else -5
                elif action=="delete":
                    rc=1 if name in expected else -5
                    if rc==1:del expected[name]
                elif action=="rename":
                    args.append(target.decode())
                    rc=-5 if name not in expected else (-6 if target in expected and target!=name else 1)
                    if rc==1:expected[target]=expected.pop(name)
                else:
                    idx=r.randrange(9);args=[idx];rc=len(sorted(expected)[idx]) if idx<len(expected) else -5
                seen=invoke(disk,action,*args);assert seen["rc"]==rc,(seed,i,action,args,seen,rc)
                if action=="read" and rc>=0:assert bytes.fromhex(seen["hex"])==expected[name]
                if action=="list" and rc>=0:assert bytes.fromhex(seen["hex"])==sorted(expected)[idx]
                if expected==old:assert seen["writes"]==0
                else: assert seen["writes"]==17
                if action=="write" and rc==1 and expected==old:noop+=1
                writes+=seen["writes"]
                check(disk,expected)
            random_stats.append({"seed":seed,"operations":240,"files_final":len(expected)})
        out["random_oracle"]={"panels":random_stats,"all_raw_states_matched":True,"observed_sector_writes":writes,
                             "successful_noop_writes":noop,"sector_writes_avoided":17*noop}
        # Capacity cases independent of random panels.
        disk.write_bytes(BLANK);assert invoke(disk,"format")["rc"]==1
        for i in range(8):assert invoke(disk,"create",f"/c{i}")["rc"]==1
        assert invoke(disk,"create","/overflow")["rc"]==-7 and invoke(disk,"rename","/c0","/c1")["rc"]==-6
        assert invoke(disk,"delete","/c4")["rc"]==1 and invoke(disk,"create","/overflow")["rc"]==1
        check(disk,{(f"/c{i}".encode()):b"" for i in range(8) if i!=4}|{b"/overflow":b""})
        # Every I/O callback cut on a fresh two-bank disk.
        disk.write_bytes(BLANK);assert invoke(disk,"format")["rc"]==1
        assert invoke(disk,"create","/state")["rc"]==1
        old=b"A"*960;new=b"B"*960
        assert invoke(disk,"write","/state",old.hex())["rc"]==1
        parent=disk.read_bytes();oldmap={b"/state":old};newmap={b"/state":new}
        assert state(disk)[1]==oldmap
        probe=invoke(disk,"write","/state",new.hex())
        assert probe["rc"]==1 and probe["calls"]==70 and probe["writes"]==17
        for fault in range(1,probe["calls"]+1):
            disk.write_bytes(parent)
            result=invoke(disk,"write","/state",new.hex(),env={"NXFS_FAIL_AT":str(fault)})
            assert result["rc"]==-4,(fault,result)
            assert invoke(disk,"mount")["rc"]==1
            assert state(disk)[1] in (oldmap,newmap)
        for fault in range(35,71):
            disk.write_bytes(parent)
            invoke(disk,"write","/state",new.hex(),env={"NXFS_CRASH_AFTER":str(fault)},crashed=True)
            assert invoke(disk,"mount")["rc"]==1
            assert state(disk)[1] in (oldmap,newmap)
        torn_stages=list(range(35,51))+[52]
        for fault in torn_stages:
            disk.write_bytes(parent)
            result=invoke(disk,"write","/state",new.hex(),env={"NXFS_TORN_AT":str(fault)})
            assert result["rc"]==-4
            assert invoke(disk,"mount")["rc"]==1
            assert state(disk)[1] in (oldmap,newmap)
        out["transaction_recovery"]={"io_failure_cuts":70,"actual_process_exit_cuts":36,
            "torn_write_cuts":len(torn_stages),"all_recovered_old_or_new":True}
        # Mutate current bank payload, header and canonicality; fallback old bank.
        valid_banks=[parse_bank(parent,b) for b in [0,1]]
        newest=max(range(2),key=lambda b:valid_banks[b][0])
        base=(FIRST+17*newest)*SECTOR
        for offset in (0,16,32,512+64,512+1023):
            raw=bytearray(parent);raw[base+offset]^=1;disk.write_bytes(raw)
            assert invoke(disk,"mount")["rc"]==1
            assert state(disk)==valid_banks[1-newest]
        # Corrupt canonical record padding while repairing CRCs; parser must still reject.
        raw=bytearray(parent);raw[base+512+50]=1
        struct.pack_into("<I",raw,base+28,zlib.crc32(raw[base+512:base+17*SECTOR]))
        struct.pack_into("<I",raw,base+32,0);struct.pack_into("<I",raw,base+32,zlib.crc32(raw[base:base+512]))
        disk.write_bytes(raw);assert invoke(disk,"mount")["rc"]==1 and state(disk)==valid_banks[1-newest]
        # Both banks invalid: reject mount and refuse destructive format.
        raw=bytearray(parent)
        raw[FIRST*SECTOR]^=1;raw[(FIRST+17)*SECTOR]^=1;disk.write_bytes(raw)
        assert invoke(disk,"mount")["rc"]==-3
        assert invoke(disk,"format")["rc"]==-3 and disk.read_bytes()==raw
        # Virgin header with nonzero unknown payload isn't an implicit empty fs.
        raw=bytearray(BLANK);raw[(FIRST+1)*SECTOR]=7;disk.write_bytes(raw)
        assert invoke(disk,"mount")["rc"]==-3 and invoke(disk,"format")["rc"]==-3
        out["corruption_controls"]={"single_bank_fallback":6,"dual_bank_refusal":True,
            "dirty_virgin_refused":True,"protected_adjacent_sectors_unchanged":True}
        # Clear measured no-op write optimization in isolated repeat panel.
        disk.write_bytes(BLANK);assert invoke(disk,"format")["rc"]==1
        assert invoke(disk,"create","/x")["rc"]==1
        data=b"0123456789"*96
        assert invoke(disk,"write","/x",data.hex())["writes"]==17
        original=disk.read_bytes()
        t=perf_counter()
        for i in range(64):
            r=invoke(disk,"write","/x",data.hex());assert r["rc"]==1 and r["writes"]==0 and r["flushes"]==0
            assert disk.read_bytes()==original
        out["noop_optimization"]={"repeats":64,"actual_written_sectors":0,
            "unconditional_full_snapshot_equivalent_sectors":64*17,
            "avoided_flushes":64*2,"seconds":perf_counter()-t,"byte_exact_unchanged":True}
    out["native_process_invocations"]=calls;out["seconds"]=perf_counter()-start
    return out

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("executable",type=Path);p.add_argument("--output",type=Path);a=p.parse_args()
    report=main(a.executable.resolve());body=json.dumps(report,indent=2)+"\n"
    if a.output:a.output.write_text(body)
    print(body,end="")
