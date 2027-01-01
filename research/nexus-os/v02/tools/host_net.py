"""Private, in-memory Ethernet fixture for NEXUS-QOS native UDP verification.
No network forwarding, raw host NIC traffic, or external addresses."""
import struct,zlib,socket
GUEST=bytes.fromhex("525400112233");PEER=bytes.fromhex("525400aabb01")
GIP=bytes([10,42,0,2]);PIP=bytes([10,42,0,1])
FRAME=struct.Struct(">4sBBBBQQQQII")

def checksum(data):
    if len(data)%2:data+=b"\0"
    total=sum(struct.unpack(">"+"H"*(len(data)//2),data))
    while total>>16:total=(total&65535)+(total>>16)
    return 65535^total

def payload(kind,seq,n,mask,count=0,status=0):
    x=FRAME.pack(b"NQNP",1,kind,1,0,seq,n,mask,count,status,0)
    return x[:44]+struct.pack(">I",zlib.crc32(x[:44]))

def parse_payload(packet):
    assert len(packet)==48
    magic,version,kind,op,flags,seq,n,mask,count,status,crc=FRAME.unpack(packet)
    if (magic,version,kind,op,flags,count,status)!=(b"NQNP",1,1,1,0,0,0) or not seq or not 1<=n<=100_000_000 or crc!=zlib.crc32(packet[:44]):
        raise ValueError("invalid guest request")
    return seq,n,mask

def udp_frame(srcmac,dstmac,src,dst,sport,dport,p,seq=1):
    udp=struct.pack(">HHHH",sport,dport,8+len(p),0)+p
    ck=checksum(src+dst+struct.pack(">BBH",0,17,len(udp))+udp) or 65535
    udp=udp[:6]+struct.pack(">H",ck)+udp[8:]
    ip=struct.pack(">BBHHHBBH",0x45,0,20+len(udp),seq&65535,0x4000,64,17,0)+src+dst
    ip=ip[:10]+struct.pack(">H",checksum(ip))+ip[12:]
    return dstmac+srcmac+b"\x08\x00"+ip+udp

def arp_reply(frame):
    if len(frame)<42 or frame[:6]!=b"\xff"*6 or frame[6:14]!=GUEST+b"\x08\x06":
        raise ValueError("not guest ARP")
    if frame[14:22]!=struct.pack(">HHBBH",1,0x800,6,4,1) or frame[22:32]!=GUEST+GIP or frame[32:42]!=b"\0"*6+PIP:
        raise ValueError("invalid ARP request")
    reply=GUEST+PEER+b"\x08\x06"+struct.pack(">HHBBH",1,0x800,6,4,2)+PEER+PIP+GUEST+GIP
    return reply.ljust(60,b"\0")

def parse_guest(frame):
    if len(frame)<90 or frame[:14]!=PEER+GUEST+b"\x08\x00":
        raise ValueError("wrong Ethernet")
    ip=frame[14:34];udp=frame[34:90]
    if ip[0]!=0x45 or int.from_bytes(ip[2:4],"big")!=76 or ip[12:20]!=GIP+PIP or ip[9]!=17 or checksum(ip):
        raise ValueError("wrong IPv4")
    if struct.unpack(">HHH",udp[:6])!=(42425,42424,56) or not int.from_bytes(udp[6:8],"big") or checksum(GIP+PIP+struct.pack(">BBH",0,17,56)+udp):
        raise ValueError("wrong UDP")
    return parse_payload(udp[8:])

def parity_brute(n,mask):
    return sum((i&mask).bit_count()%2 for i in range(n))

def reply_frame(seq,n,mask,count,*,status=0):
    return udp_frame(PEER,GUEST,PIP,GIP,42424,42425,payload(2,seq,n,mask,count,status),seq)

def readexact(sock,n):
    b=bytearray()
    while len(b)<n:
        p=sock.recv(n-len(b))
        if not p:
            if not b:return None
            raise ValueError("short socket frame")
        b.extend(p)
    return bytes(b)

def recv_eth(sock):
    header=readexact(sock,4)
    if header is None:return None
    n=int.from_bytes(header,"big")
    if not 14<=n<=1514:raise ValueError("frame length outside fixture")
    data=readexact(sock,n)
    if data is None:raise ValueError("missing frame")
    return data

def send_eth(sock,frame):
    if not 14<=len(frame)<=1514:raise ValueError("Ethernet bounds")
    sock.sendall(struct.pack(">I",len(frame))+frame)
