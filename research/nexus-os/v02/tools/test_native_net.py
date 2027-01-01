import ctypes as C,random,json,sys,struct,socket,threading
from pathlib import Path
from host_net import *
class Net(C.Structure):
    _fields_=[(x,C.c_uint64) for x in ("seq","n","mask","count","started","last_arp")]+[(x,C.c_uint32) for x in ("status","arp_attempts","ignored","tx","rx","diagnostic")]+[("mac",C.c_uint8*6),("peer",C.c_uint8*6)]
U=C.c_uint32;V=C.c_uint64;B=C.c_uint8;P=C.POINTER(B)
def buf(data):return (B*len(data)).from_buffer_copy(data)
def run(lib,out):
    a=C.CDLL(str(lib.resolve()))
    a.nx_net_checksum.argtypes=[P,U];a.nx_net_checksum.restype=C.c_uint16
    a.nx_net_protocol_begin.argtypes=[C.POINTER(Net),V,V,V];a.nx_net_protocol_begin.restype=C.c_int
    a.nx_net_arp_request.argtypes=[P,P,U];a.nx_net_arp_request.restype=U
    a.nx_net_arp_reply.argtypes=[P,U,P,P];a.nx_net_arp_reply.restype=C.c_int
    a.nx_net_request.argtypes=[C.POINTER(Net),P,U];a.nx_net_request.restype=U
    a.nx_net_reply.argtypes=[C.POINTER(Net),P,U,C.POINTER(V)];a.nx_net_reply.restype=C.c_int
    rng=random.Random(202701011312);checksum_cases=500
    for _ in range(checksum_cases):
        n=rng.randrange(1,1515);x=rng.randbytes(n)
        assert a.nx_net_checksum(buf(x),n)==checksum(x)
    s=Net();outbuf=(B*1514)();positive=0;bad=0;seq=0
    for _ in range(240):
        n=rng.randrange(1,4000);mask=rng.getrandbits(64);seq+=1
        assert a.nx_net_protocol_begin(C.byref(s),n,mask,seq)==1 and s.seq==seq
        before=bytes(s);assert not a.nx_net_protocol_begin(C.byref(s),n,mask,seq) and bytes(s)==before
        assert a.nx_net_arp_request(s.mac,outbuf,len(outbuf))==60
        arp=arp_reply(bytes(outbuf[:60]));assert a.nx_net_arp_reply(buf(arp),len(arp),s.mac,s.peer)==1
        assert bytes(s.peer)==PEER;s.status=2
        assert a.nx_net_request(C.byref(s),outbuf,len(outbuf))==90
        req=bytes(outbuf[:90]);assert parse_guest(req)==(seq,n,mask)
        count=parity_brute(n,mask);good=reply_frame(seq,n,mask,count)
        v=V(0xdeadbeef);assert a.nx_net_reply(C.byref(s),buf(good),len(good),C.byref(v))==1 and v.value==count
        positive+=1
        variants=[(reply_frame(seq,n,mask,count^1),-1),(reply_frame(seq,n+1,mask,count),-1),
                  (reply_frame(seq,n,mask^1,count),-1),(reply_frame(seq,n,mask,count,status=1),-1),
                  (reply_frame(seq+1,n,mask,count),0),(good[:-1],0)]
        for idx in (0,6,12,14,24,33,40,47,63,89):
            b=bytearray(good);b[idx]^=1;variants.append((bytes(b),0))
        for frame,rc in variants:
            v.value=0xdeadbeef
            assert a.nx_net_reply(C.byref(s),buf(frame),len(frame),C.byref(v))==rc and v.value==0xdeadbeef,(seq,rc,frame.hex())
            bad+=1
        peer=(B*6)(*([123]*6));badarp=bytearray(arp);badarp[38]^=1
        assert not a.nx_net_arp_reply(buf(badarp),len(badarp),s.mac,peer) and bytes(peer)==b"{"*6
        s.status=3
    for n in (0,100000001):
        before=bytes(s);assert not a.nx_net_protocol_begin(C.byref(s),n,0,0) and bytes(s)==before
    l,r=socket.socketpair();errors=[]
    def f():
        try:
            with r:
                arp=recv_eth(r);send_eth(r,arp_reply(arp))
                req=recv_eth(r);q,n,m=parse_guest(req);send_eth(r,reply_frame(q,n,m,parity_brute(n,m)))
        except Exception as e:errors.append(str(e))
    t=threading.Thread(target=f);t.start()
    with l:
        for i in (0,):
            s.status=3;assert a.nx_net_protocol_begin(C.byref(s),12345,39,0)
            a.nx_net_arp_request(s.mac,outbuf,len(outbuf));send_eth(l,bytes(outbuf[:60]))
            x=recv_eth(l);assert a.nx_net_arp_reply(buf(x),len(x),s.mac,s.peer);s.status=2
            a.nx_net_request(C.byref(s),outbuf,len(outbuf));send_eth(l,bytes(outbuf[:90]))
            x=recv_eth(l);v=V();assert a.nx_net_reply(C.byref(s),buf(x),len(x),C.byref(v)) and v.value==parity_brute(12345,39)
    t.join(5);assert not t.is_alive() and not errors
    out.write_text(json.dumps({"status":"passed","checksum_cases":checksum_cases,"independent_exact_parity_cases":positive,
      "hostile_or_unrelated_frames":bad,"arp_hostile_cases":positive,"actual_unix_socket_exchange":True,
      "scope":"host linked C protocol proof; QEMU device proof separate"},indent=2)+"\n")
    print("R11 native Ethernet/ARP/IPv4/UDP protocol and exact verifier PASS")
if __name__=="__main__":run(Path(sys.argv[1]),Path(sys.argv[2]))
