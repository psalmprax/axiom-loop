"""Independent Python wire implementation for private R17 DHCP/ARP fixtures.
No C implementation or host network sockets imported here."""
import ipaddress
import struct

BROADCAST = b"\xff"*6
SERVER_MAC = bytes.fromhex("525400abcd01")
GATEWAY_MAC = bytes.fromhex("525400abcd02")
def ip(s):
    return int(ipaddress.IPv4Address(s))
def ipv(n):
    return struct.pack("!I",n)
def checksum(data):
    data+=b"\x00"*(len(data)%2)
    s=sum(struct.unpack("!%dH"%(len(data)//2),data))
    while s>>16:s=(s&0xffff)+(s>>16)
    return (~s)&0xffff
def tlv(tag,data):
    return bytes([tag,len(data)])+data
def opts(msg,server,address,mask,router,dns,lease):
    fields=tlv(53,bytes([msg]))+tlv(54,ipv(server))
    if msg!=6:
        fields+=tlv(1,ipv(mask))+tlv(3,ipv(router))+tlv(6,ipv(dns))+tlv(51,ipv(lease))
    return fields+b"\xff"
def reply(mac,xid,msg=2,address=ip("10.47.0.17"),mask=ip("255.255.255.0"),
          router=ip("10.47.0.1"),dns=ip("10.47.0.53"),server=ip("10.47.0.2"),lease=600,
          source_mac=SERVER_MAC, options=None, source_ip=None,dest_ip=0xffffffff,
          dest_mac=BROADCAST,frag=0,udp_checksum=True,chaddr=None):
    if msg==6:address=0
    body=bytearray(240);body[:4]=bytes((2,1,6,0));body[4:8]=ipv(xid);body[16:20]=ipv(address)
    body[28:34]=chaddr if chaddr is not None else mac
    body[236:240]=bytes.fromhex("63825363")
    body+=opts(msg,server,address,mask,router,dns,lease) if options is None else options
    body+=b"\x00"*max(0,300-len(body))
    source_ip=server if source_ip is None else source_ip
    udplen=len(body)+8
    udp=struct.pack("!4H",67,68,udplen,0)+body
    c=checksum(ipv(source_ip)+ipv(dest_ip)+struct.pack("!BBH",0,17,udplen)+udp)
    if udp_checksum:udp=udp[:6]+struct.pack("!H",c or 65535)+udp[8:]
    header=struct.pack("!BBHHHBBHII",0x45,0,len(udp)+20,1,frag,64,17,0,source_ip,dest_ip)
    header=header[:10]+struct.pack("!H",checksum(header))+header[12:]
    return dest_mac+source_mac+b"\x08\x00"+header+udp
def arp(mac,address=ip("10.47.0.17"),router=ip("10.47.0.1"),peer=GATEWAY_MAC):
    return (mac+peer+b"\x08\x06"+struct.pack("!HHBBH",1,0x800,6,4,2)+peer+ipv(router)+mac+ipv(address)).ljust(60,b"\x00")
def read_options(p):
    result={};i=0
    while i<len(p):
        t=p[i];i+=1
        if t==0:continue
        if t==255:
            assert not any(p[i:]);return result
        assert t not in result and i<len(p)
        n=p[i];i+=1
        assert i+n<=len(p)
        result[t]=p[i:i+n];i+=n
    raise AssertionError("missing END")
def parse_client(frame,mac):
    assert len(frame)==342 and frame[:14]==BROADCAST+mac+b"\x08\x00"
    header=frame[14:34];udp=frame[34:]
    assert header[0]==0x45 and checksum(header)==0
    assert struct.unpack_from("!H",header,2)[0]==328 and header[9]==17
    assert header[12:20]==b"\x00"*4+b"\xff"*4
    assert struct.unpack_from("!3H",udp)==(68,67,308)
    assert checksum(header[12:20]+b"\x00\x11"+struct.pack("!H",len(udp))+udp)==0
    body=udp[8:];assert body[:4]==bytes((1,1,6,0)) and body[28:34]==mac and body[236:240]==bytes.fromhex("63825363")
    assert body[10:12]==bytes.fromhex("8000")
    fields=read_options(body[240:])
    assert fields[61]==b"\x01"+mac and fields[55]==bytes((1,3,6,51,54)) and fields[57]==struct.pack("!H",576)
    assert fields[53] in (b"\x01",b"\x03")
    return struct.unpack_from("!I",body,4)[0],fields
