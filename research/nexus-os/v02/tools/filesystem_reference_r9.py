"""Independent raw-disk, binary-export and recovery oracle for native R9 files."""
from __future__ import annotations
import argparse,copy,hashlib,json,os,random,struct,subprocess,tempfile,zlib
from pathlib import Path
from time import perf_counter

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument("--host",type=Path,required=True);parser.add_argument("--legacy",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);cli=parser.parse_args();HOST=cli.host.resolve();LEGACY=cli.legacy.resolve()
S=512;FIRST=3;LAST=36
PREFIX=bytes((17*i+31)%256 for i in range(3*S))
SUFFIX=bytes((73*i+3)%256 for i in range(2*S))
BLANK=PREFIX+b"\0"*(34*S)+SUFFIX
RES=b"/.nexus-opt"

def bank(raw,b):
    off=(FIRST+17*b)*S;h=raw[off:off+S];p=raw[off+S:off+17*S]
    if h[:8]!=b"NXFSv001":return None
    v,which,seq,n,crc,hcrc=struct.unpack_from("<IIQIII",h,8)
    if (v,which,n)!=(1,b,8192) or not seq or (seq-1)%2!=b:return None
    if zlib.crc32(p)!=crc or zlib.crc32(h[:32]+b"\0"*4+h[36:])!=hcrc or any(h[36:]):return None
    result={};prev=b"";empty=False
    for at in range(0,8192,1024):
        r=p[at:at+1024];k=r[0];length=struct.unpack_from("<H",r,2)[0]
        if k==0:
            if any(r):return None
            empty=True;continue
        name=r[4:4+k]
        if empty or k>31 or length>960 or r[1] or name in (b".",b"..") or name<=prev:return None
        if not all(c in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-" for c in name):return None
        if any(r[4+k:64]) or any(r[64+length:]):return None
        prev=name;result[b"/"+name]=r[64:64+length]
    return seq,result

def state(disk):
    raw=disk.read_bytes();assert raw[:FIRST*S]==PREFIX and raw[(LAST+1)*S:]==SUFFIX
    valid=[x for b in (0,1) if (x:=bank(raw,b)) is not None]
    return max(valid,key=lambda x:x[0]) if valid else None

def export_parse(raw):
    assert len(raw)>=64 and raw[:8]==b"NXUSER01"
    v,n,seq,payload_len,flags=struct.unpack_from("<IIQII",raw,8)
    assert v==1 and 0<=n<=8 and seq>0 and flags==0
    payload=raw[64:];assert payload_len==len(payload) and hashlib.sha256(payload).digest()==raw[32:64]
    items={};at=64;prev=b""
    for _ in range(n):
        plen,dlen,crc=struct.unpack_from("<HHI",raw,at)
        digest=raw[at+8:at+40];at+=40
        path=raw[at:at+plen];at+=plen
        data=raw[at:at+dlen];at+=dlen
        assert 2<=plen<=32 and len(path)==plen and path.startswith(b"/") and path>prev and path!=RES
        assert dlen<=960 and len(data)==dlen and zlib.crc32(data)==crc and hashlib.sha256(data).digest()==digest
        items[path]=data;prev=path
    assert at==len(raw) and len(items)==n
    return seq,items

class Runner:
    calls=0
    def invoke(self,disk,*args,env=None,crashed=False,legacy=False):
        self.calls+=1;e={**os.environ,"NXFS_FAIL_AT":"0","NXFS_TORN_AT":"0","NXFS_CRASH_AFTER":"0",**(env or {})}
        r=subprocess.run([str(LEGACY if legacy else HOST),str(disk),*map(str,args)],env=e,text=True,capture_output=True,check=False)
        if crashed:
            assert r.returncode==91,(args,r.returncode,r.stdout,r.stderr)
            assert disk.read_bytes()[:FIRST*S]==PREFIX and disk.read_bytes()[(LAST+1)*S:]==SUFFIX
            return
        assert r.returncode==0,(args,r.returncode,r.stdout,r.stderr)
        result=json.loads(r.stdout);assert result["range_fail"]==0 and (legacy or result["output_canary"]==1),result
        raw=disk.read_bytes();assert raw[:FIRST*S]==PREFIX and raw[(LAST+1)*S:]==SUFFIX
        return result
    def exact(self,disk,expected):
        observed=state(disk);assert observed is not None and observed[1]==expected,(observed,expected)
        return observed[0]
    def stat(self,disk,path,data,seq):
        r=self.invoke(disk,"stat",path.decode());assert r["rc"]==56 and r["writes"]==r["flushes"]==0
        raw=bytes.fromhex(r["hex"]);version,n,generation,crc,flags=struct.unpack_from("<IIQII",raw,0)
        assert (version,n,generation,crc,flags)==(1,len(data),seq,zlib.crc32(data),0)
        assert raw[24:]==hashlib.sha256(data).digest()
        return r
    def export(self,disk,expected,seq):
        r=self.invoke(disk,"export");assert r["rc"]==len(bytes.fromhex(r["hex"])) and r["writes"]==r["flushes"]==0
        assert export_parse(bytes.fromhex(r["hex"]))==(seq,{k:v for k,v in expected.items() if k!=RES})
        return r

def randomized(r,disk):
    panels=[];sha_replays=0;export_replays=0;all_ops=0
    for seed in (202701011050,202701011051,202701011052):
        disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
        assert r.invoke(disk,"raw-create",RES.decode())["rc"]==1
        assert r.invoke(disk,"write",RES.decode(),b"internal-secret-checkpoint".hex())["rc"]==1
        expected={RES:b"internal-secret-checkpoint"};prng=random.Random(seed)
        for i in range(240):
            path=f"/f{prng.randrange(12):02}".encode();dst=f"/f{prng.randrange(12):02}".encode()
            action=prng.choice(("create-data","copy","copy-if","write","delete","rename","stat","export","read"))
            old=copy.deepcopy(expected);seq=r.exact(disk,expected);args=[path.decode()]
            user_n=len(expected)-1
            if action=="create-data":
                data=prng.randbytes(prng.choice((0,1,7,55,56,63,64,65,127,128,255,512,960)))
                args.append(data.hex());rc=-6 if path in expected else (-7 if user_n>=7 else 1)
                if rc==1:expected[path]=data
            elif action in ("copy","copy-if"):
                args.append(dst.decode());rc=-5 if path not in expected else (-6 if dst in expected else (-7 if user_n>=7 else 1))
                if action=="copy-if":
                    good=prng.choice((True,True,False));digest=hashlib.sha256(expected.get(path,b"")).hexdigest()
                    args.extend((str(seq if good else seq+1),digest))
                    if path in expected and dst not in expected and not good:rc=-12
                if rc==1:expected[dst]=expected[path]
            elif action=="write":
                data=expected.get(path,b"") if prng.random()<.25 else prng.randbytes(prng.choice((0,1,64,960)))
                args.append(data.hex());rc=1 if path in expected else -5
                if rc==1:expected[path]=data
            elif action=="delete":
                rc=1 if path in expected else -5
                if rc==1:del expected[path]
            elif action=="rename":
                args.append(dst.decode());rc=-5 if path not in expected else (-6 if dst in expected and dst!=path else 1)
                if rc==1:expected[dst]=expected.pop(path)
            elif action=="stat":rc=56 if path in expected else -5
            elif action=="read":rc=len(expected[path]) if path in expected else -5
            else:
                r.export(disk,expected,seq);export_replays+=1;all_ops+=1;continue
            val=r.invoke(disk,action,*args);assert val["rc"]==rc,(seed,i,action,args[:2],val,rc)
            if action=="read" and rc>=0:assert bytes.fromhex(val["hex"])==expected[path]
            if action=="stat" and rc==56:
                raw=bytes.fromhex(val["hex"]);assert struct.unpack_from("<IIQII",raw)==(1,len(expected[path]),seq,zlib.crc32(expected[path]),0)
                assert raw[24:]==hashlib.sha256(expected[path]).digest();sha_replays+=1
            assert val["writes"]==(17 if old!=expected else 0),(seed,i,action,val)
            post=r.exact(disk,expected);assert post==(seq+1 if old!=expected else seq)
            if i%7==0:r.export(disk,expected,post);export_replays+=1
            all_ops+=1
        r.export(disk,expected,r.exact(disk,expected));export_replays+=1
        panels.append({"seed":seed,"operations":240,"final_user_files":len(expected)-1})
    return {"panels":panels,"operations":all_ops,"sha_stat_matches":sha_replays,"export_matches":export_replays,"all_raw_states_matched":True}

def sha_boundaries(r,disk):
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    prng=random.Random(243746)
    sizes=[0,1,2,3,7,31,32,55,56,57,63,64,65,127,128,129,255,256,257,511,512,513,959,960]+[prng.randrange(961) for _ in range(100)]
    for i,n in enumerate(sizes):
        data=b"abc" if n==3 and i==3 else prng.randbytes(n)
        assert r.invoke(disk,"create-data","/hash",data.hex())["rc"]==1
        seq=r.exact(disk,{b"/hash":data});r.stat(disk,b"/hash",data,seq)
        r.export(disk,{b"/hash":data},seq)
        assert r.invoke(disk,"delete","/hash")["rc"]==1
    return len(sizes)

def recovery(r,disk,operation):
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    data=bytes((i*93+1)%256 for i in range(960))
    assert r.invoke(disk,"create-data","/src",data.hex())["rc"]==1
    assert r.invoke(disk,"raw-create",RES.decode())["rc"]==1
    assert r.invoke(disk,"write",RES.decode(),b"opaque".hex())["rc"]==1
    parent=disk.read_bytes();seq,old=state(disk)
    child={**old,b"/dest":data}
    args=("copy","/src","/dest") if operation=="copy" else ("create-data","/dest",data.hex())
    probe=r.invoke(disk,*args);assert probe["rc"]==1 and probe["calls"]==70 and probe["writes"]==17 and probe["flushes"]==2
    assert state(disk)==(seq+1,child)
    # Legacy binary can read actual native new-format snapshot (same layout).
    legacy=r.invoke(disk,"read","/dest",legacy=True);assert bytes.fromhex(legacy["hex"])==data
    for fault in range(1,71):
        disk.write_bytes(parent);v=r.invoke(disk,*args,env={"NXFS_FAIL_AT":str(fault)});assert v["rc"]==-4
        assert r.invoke(disk,"mount")["rc"]==1
        assert state(disk) in ((seq,old),(seq+1,child))
    for fault in range(35,71):
        disk.write_bytes(parent);r.invoke(disk,*args,env={"NXFS_CRASH_AFTER":str(fault)},crashed=True)
        assert r.invoke(disk,"mount")["rc"]==1 and state(disk) in ((seq,old),(seq+1,child))
    for fault in [*range(35,51),52]:
        disk.write_bytes(parent);v=r.invoke(disk,*args,env={"NXFS_TORN_AT":str(fault)});assert v["rc"]==-4
        assert r.invoke(disk,"mount")["rc"]==1 and state(disk) in ((seq,old),(seq+1,child))
    return {"io_cuts":70,"actual_process_exits":36,"torn_sector_cuts":17,"old_or_complete_new_only":True,"legacy_reader_exact":True}

def negatives(r,disk):
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    assert r.invoke(disk,"create-null","/src")["rc"]==1
    assert r.invoke(disk,"raw-create",RES.decode())["rc"]==1
    assert r.invoke(disk,"write",RES.decode(),b"never-export-this".hex())["rc"]==1
    seq,expected=state(disk);before=disk.read_bytes();cases=[]
    def refuse(label,args,rc):
        v=r.invoke(disk,*args);assert v["rc"]==rc and v["writes"]==v["flushes"]==0 and disk.read_bytes()==before,(label,v)
        cases.append(label)
    refuse("reserved-stat",("stat",RES.decode()),-13)
    refuse("reserved-source-copy",("copy",RES.decode(),"/dest"),-13)
    refuse("reserved-target-copy",("copy","/src",RES.decode()),-13)
    refuse("reserved-create",("create-data",RES.decode(),"00"),-13)
    refuse("duplicate-copy",("copy","/src","/src"),-6)
    refuse("missing-source",("copy","/nope","/dest"),-5)
    refuse("short-stat",("stat","/src",55),-8)
    refuse("null-stat",("stat-null","/src"),-1)
    refuse("short-export",("export",63),-8)
    refuse("null-export",("export-null",8320),-1)
    refuse("null-data-nonempty",("null-data-bad","/q"),-1)
    refuse("oversize",("create-data","/q",(b"z"*961).hex()),-1)
    refuse("malformed-nul",("nul-path","/q"),-1)
    for path in ("","/","a","/.","/..","/a/b","/ü","/"+32*"x"):
        refuse("invalid-path-"+repr(path),("create-data",path,"00"),-1)
    sha=hashlib.sha256(b"").hexdigest()
    refuse("stale-generation",("copy-if","/src","/dest",seq+1,sha),-12)
    refuse("stale-sha",("copy-if","/src","/dest",seq,"00"*32),-12)
    refuse("short-guard",("copy-if","/src","/dest",seq,"00"*31),-1)
    refuse("zero-generation",("copy-if","/src","/dest",0,sha),-1)
    assert r.invoke(disk,"copy-if","/src","/dest",seq,sha)["rc"]==1
    expected[b"/dest"]=b"";r.export(disk,expected,r.exact(disk,expected))
    # Cap is enforced internally even if there is no internal optimizer file.
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    for i in range(7):assert r.invoke(disk,"create-data",f"/c{i}","aa")["rc"]==1
    before=disk.read_bytes()
    refuse("user-capacity-create",("create-data","/overflow","aa"),-7)
    refuse("user-capacity-copy",("copy","/c0","/overflow"),-7)
    assert r.invoke(disk,"raw-create",RES.decode())["rc"]==1
    # A legacy raw eight-user-file disk is preserved and exported (no truncation).
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    for i in range(8):
        path="/"+str(i).rjust(31,"x");assert r.invoke(disk,"raw-create",path)["rc"]==1
        assert r.invoke(disk,"write",path,(b"z"*960).hex())["rc"]==1
    seq,expected=state(disk);v=r.export(disk,expected,seq);assert v["rc"]==8320
    before=disk.read_bytes();refuse("legacy-full-copy",("copy",next(iter(expected)).decode(),"/new"),-7)
    cases.append("legacy-eight-files-exported-no-truncation")
    return cases

def compare_baseline(r,disk):
    data=b"q"*960;disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    assert r.invoke(disk,"create-data","/src",data.hex())["rc"]==1
    original=disk.read_bytes();base_seq,old=state(disk)
    one=r.invoke(disk,"copy","/src","/copy");assert state(disk)==(base_seq+1,{**old,b"/copy":data})
    disk.write_bytes(original)
    read=r.invoke(disk,"read","/src");assert bytes.fromhex(read["hex"])==data
    c=r.invoke(disk,"raw-create","/copy");w=r.invoke(disk,"write","/copy",read["hex"])
    assert state(disk)==(base_seq+2,{**old,b"/copy":data})
    # Baseline's intermediate empty destination is actual, not conjecture.
    disk.write_bytes(original);assert r.invoke(disk,"raw-create","/copy")["rc"]==1
    assert state(disk)==(base_seq+1,{**old,b"/copy":b""})
    return {"atomic_copy_sectors":one["writes"],"baseline_create_plus_write_sectors":c["writes"]+w["writes"],
            "atomic_copy_flushes":one["flushes"],"baseline_flushes":c["flushes"]+w["flushes"],
            "actual_baseline_intermediate_empty_destination":True,"atomic_copy_cold_recovery_never_partial":True}

def corruption(r,disk):
    disk.write_bytes(BLANK);assert r.invoke(disk,"format")["rc"]==1
    assert r.invoke(disk,"create-data","/x","abcd")["rc"]==1
    assert r.invoke(disk,"copy","/x","/y")["rc"]==1
    before=disk.read_bytes();banks=[bank(before,b) for b in (0,1)];newest=max(range(2),key=lambda b:banks[b][0])
    off=(FIRST+17*newest)*S
    for delta in (0,16,32,512+64,512+1023):
        raw=bytearray(before);raw[off+delta]^=1;disk.write_bytes(raw)
        assert r.invoke(disk,"mount")["rc"]==1 and state(disk)==banks[1-newest]
        seq,expected=state(disk);r.export(disk,expected,seq)
    raw=bytearray(before);raw[FIRST*S]^=1;raw[(FIRST+17)*S]^=1;disk.write_bytes(raw)
    assert r.invoke(disk,"mount")["rc"]==-3
    assert r.invoke(disk,"format")["rc"]==-3 and disk.read_bytes()==raw
    return {"single_bank_fallback":5,"dual_bank_refused":True,"no_destructive_format":True}

if __name__=="__main__":
    r=Runner();t=perf_counter()
    with tempfile.TemporaryDirectory() as td:
        disk=Path(td)/"test.disk"
        receipt={"scope":"actual Rust native filesystem host-file adapter, independently parsed NXFSv001; no physical power-loss/hardware guarantee",
                 "source_sha256":hashlib.sha256((HERE.parent/"rust/filesystem.rs").read_bytes()).hexdigest(),
                 "randomized":randomized(r,disk),"sha_boundary_stat_export_roundtrips":sha_boundaries(r,disk),
                 "transaction_recovery":{op:recovery(r,disk,op) for op in ("copy","create-data")},
                 "negative_controls":negatives(r,disk),"baseline_comparison":compare_baseline(r,disk),"corruption":corruption(r,disk)}
    receipt["native_process_invocations"]=r.calls;receipt["seconds"]=perf_counter()-t
    cli.output.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True,indent=2))
