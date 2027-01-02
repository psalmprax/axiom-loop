"""Deterministic GPT/FAT32 EFI system disk + VMware flat extent/descriptor.
No external disk-image utilities needed. Fixed 70 MiB geometry, one ESP.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct as s
import uuid
import zlib

SECTOR=512
TOTAL=143360
START=2048
PART=131072
RESERVED=32
FATS=2
ESP=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
DISK=uuid.UUID('b9f1d733-e002-4fe2-9ecd-ab2302051001')
PART_ID=uuid.UUID('e7ffa152-c93d-4c79-8bad-b61e58a91001')

def sha(data): return hashlib.sha256(data).hexdigest()
def crc(data): return zlib.crc32(data)&0xffffffff

def pe_info(data):
    if len(data)<256 or data[:2]!=b'MZ': raise ValueError('not PE')
    off=s.unpack_from('<I',data,60)[0]
    if off<64 or off+264>len(data) or data[off:off+4]!=b'PE\0\0': raise ValueError('PE header')
    machine,sections,stamp,_,_,opts,flags=s.unpack_from('<HHIIIHH',data,off+4)
    op=off+24
    if machine!=0x8664 or stamp!=0 or opts<160 or s.unpack_from('<H',data,op)[0]!=0x20b or s.unpack_from('<H',data,op+68)[0]!=10 or flags&1:
        raise ValueError('not reproducible relocatable x64 EFI application')
    entry=s.unpack_from('<I',data,op+16)[0]; image_size=s.unpack_from('<I',data,op+56)[0]
    rel,size=s.unpack_from('<II',data,op+112+5*8)
    if not 0<entry<image_size or not 0<rel<image_size or size<12 or rel+size>image_size:raise ValueError('entry or relocation')
    sect=op+opts; exec_entry=False; reloc_file=None
    if not 1<=sections<=96 or sect+40*sections>len(data):raise ValueError('section table')
    for i in range(sections):
        _,virt,rva,raw,pointer,_,_,_,_,attrs=s.unpack_from('<8sIIIIIIHHI',data,sect+40*i)
        if raw and (pointer<sect+40*sections or pointer+raw>len(data)):raise ValueError('section bounds')
        if rva<=entry<rva+virt and attrs&0x20000000:exec_entry=True
        if rva<=rel and rel+size<=rva+raw:reloc_file=pointer+rel-rva
    if not exec_entry or reloc_file is None:raise ValueError('missing executable entry or relocation bytes')
    page,block=s.unpack_from('<II',data,reloc_file)
    if block<12 or block>size or not any((s.unpack_from('<H',data,reloc_file+i)[0]>>12)==10 for i in range(8,block,2)):raise ValueError('missing DIR64 base relocation')
    return {'machine':'x86_64','subsystem':'EFI application','entry_rva':entry,'image_bytes':image_size,'relocation_bytes':size,'sha256':sha(data)}

def build(efi, out, *, payload_limit=1024*1024):
    pe=pe_info(efi)
    if type(payload_limit) is not int or not 1024*1024<=payload_limit<=8*1024*1024 or len(efi)>payload_limit:raise ValueError('EFI size budget')
    out.mkdir(parents=True,exist_ok=True)
    disk=bytearray(TOTAL*SECTOR)
    def write(lba,data): disk[lba*SECTOR:lba*SECTOR+len(data)]=data
    mbr=bytearray(SECTOR);mbr[446:462]=s.pack('<B3sB3sII',0,b'\0\x02\0',0xee,b'\xff\xff\xff',1,TOTAL-1);mbr[510:]=b'\x55\xaa';write(0,mbr)
    entries=bytearray(128*128);entries[:128]=s.pack('<16s16sQQQ72s',ESP.bytes_le,PART_ID.bytes_le,START,START+PART-1,0,'NEXUS EFI'.encode('utf-16le'))
    def gpt(current,backup,table):
        h=bytearray(SECTOR);s.pack_into('<8sIIIIQQQQ16sQIII',h,0,b'EFI PART',0x10000,92,0,0,current,backup,34,TOTAL-34,DISK.bytes_le,table,128,128,crc(entries));s.pack_into('<I',h,16,crc(h[:92]));return h
    write(1,gpt(1,TOTAL-1,2));write(2,entries);write(TOTAL-33,entries);write(TOTAL-1,gpt(TOTAL-1,1,TOTAL-33))
    fat_sectors=1
    while True:
        clusters=PART-RESERVED-FATS*fat_sectors
        needed=((clusters+2)*4+511)//512
        if needed<=fat_sectors:break
        fat_sectors=needed
    if not 65525<=clusters<0x0ffffff5:raise ValueError('not FAT32 geometry')
    v=bytearray(SECTOR);v[:3]=b'\xeb\x58\x90';v[3:11]=b'NEXUSQOS'
    s.pack_into('<HBHBHHBHHHII',v,11,512,1,RESERVED,FATS,0,0,0xf8,0,63,255,START,PART)
    s.pack_into('<IHHIHH',v,36,fat_sectors,0,0,2,1,6)
    v[64]=0x80;v[66]=0x29;s.pack_into('<I',v,67,0x4e515631);v[71:82]=b'NEXUS EFI  ';v[82:90]=b'FAT32   ';v[510:]=b'\x55\xaa'
    write(START,v);write(START+6,v)
    count=(len(efi)+511)//512
    fs=bytearray(SECTOR);s.pack_into('<I',fs,0,0x41615252);s.pack_into('<III',fs,484,0x61417272,clusters-(3+count),5+count);s.pack_into('<I',fs,508,0xaa550000);write(START+1,fs);write(START+7,fs)
    fat=bytearray(fat_sectors*SECTOR)
    def setfat(i,value):s.pack_into('<I',fat,4*i,value)
    for i,value in enumerate([0x0ffffff8,0x0fffffff,0x0fffffff,0x0fffffff,0x0fffffff]):setfat(i,value)
    for i in range(5,5+count):setfat(i,0x0fffffff if i==4+count else i+1)
    for i in range(FATS):write(START+RESERVED+i*fat_sectors,fat)
    first=START+RESERVED+FATS*fat_sectors
    def cluster(i,data):write(first+i-2,data)
    def entry(name,attr,index,size=0):
        b=bytearray(32);b[:11]=name;b[11]=attr;s.pack_into('<H',b,20,index>>16);s.pack_into('<H',b,26,index&0xffff);s.pack_into('<I',b,28,size);return b
    cluster(2,entry(b'EFI        ',0x10,3))
    cluster(3,entry(b'.          ',0x10,3)+entry(b'..         ',0x10,0)+entry(b'BOOT       ',0x10,4))
    cluster(4,entry(b'.          ',0x10,4)+entry(b'..         ',0x10,3)+entry(b'BOOTX64 EFI',0x20,5,len(efi)))
    cluster(5,efi)
    raw=out/'NEXUS-KERNEL-flat.vmdk';raw.write_bytes(disk)
    cid=sha(disk)[:8]
    (out/'NEXUS-KERNEL.vmdk').write_text(f'# Disk DescriptorFile\nversion=1\nencoding="UTF-8"\nCID={cid}\nparentCID=ffffffff\ncreateType="monolithicFlat"\n\n# Extent description\nRW {TOTAL} FLAT "NEXUS-KERNEL-flat.vmdk" 0\n\n# The Disk Data Base\n#DDB\nddb.adapterType = "ide"\nddb.geometry.cylinders = "8"\nddb.geometry.heads = "255"\nddb.geometry.sectors = "63"\nddb.virtualHWVersion = "16"\n')
    (out/'NEXUS-KERNEL.vmx').write_text('.encoding = "UTF-8"\nconfig.version = "8"\nvirtualHW.version = "16"\ndisplayName = "NEXUS-KERNEL 0.1"\nguestOS = "other-64"\nfirmware = "efi"\nuefi.secureBoot.enabled = "FALSE"\nmemsize = "256"\nnumvcpus = "1"\nide0:0.present = "TRUE"\nide0:0.fileName = "NEXUS-KERNEL.vmdk"\nide0:0.deviceType = "disk"\nsvga.present = "TRUE"\nserial0.present = "TRUE"\nserial0.fileType = "file"\nserial0.fileName = "nexus-serial.log"\nserial0.startConnected = "TRUE"\nethernet0.present = "FALSE"\nusb.present = "FALSE"\n')
    (out/'BOOTX64.EFI').write_bytes(efi)
    checks=verify(raw,efi,payload_limit=payload_limit)
    files={p.name:{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size} for p in (raw,out/'NEXUS-KERNEL.vmdk',out/'NEXUS-KERNEL.vmx',out/'BOOTX64.EFI')}
    manifest={'revision':'0.1','scope':'native kernel bootstrap; no installed runtime','format_verification':checks,'pe':pe,'actual_vmware_boot':'not tested','files':files}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def verify(path, expected_efi, *, payload_limit=1024*1024):
    if type(payload_limit) is not int or not 1024*1024<=payload_limit<=8*1024*1024 or len(expected_efi)>payload_limit:raise ValueError("EFI size budget")
    # Independent disk reader, derives offsets from metadata rather than builder constants.
    raw=path.read_bytes(); total=len(raw)//512
    if len(raw)%512 or raw[510:512]!=b'\x55\xaa' or raw[450]!=0xee:raise ValueError('protective MBR')
    def sector(i):
        if not 0<=i<total:raise ValueError('sector bounds')
        return raw[i*512:(i+1)*512]
    def header(lba):
        h=bytearray(sector(lba));sig,ver,sz,c,_=s.unpack_from('<8sIIII',h)
        if sig!=b'EFI PART' or ver!=0x10000 or sz!=92:raise ValueError('GPT header')
        h[16:20]=b'\0'*4
        if crc(h[:sz])!=c:raise ValueError('GPT checksum')
        here,back,lo,hi,diskid,t,n,entrysize,tablecrc=s.unpack_from('<QQQQ16sQIII',h,24)
        if here!=lba or not 34<=lo<=hi<total-33 or n!=128 or entrysize!=128 or t+n*entrysize//512>total:raise ValueError('GPT geometry')
        table=raw[t*512:t*512+n*entrysize]
        if crc(table)!=tablecrc:raise ValueError('GPT table CRC')
        return back,lo,hi,diskid,table
    p=header(1);b=header(total-1)
    if p[0]!=total-1 or b[0]!=1 or p[1:]!=b[1:]:raise ValueError('GPT backup mismatch')
    kind,_,start,end,_,_=s.unpack_from('<16s16sQQQ72s',p[4])
    if kind!=ESP.bytes_le or not p[1]<=start<=end<=p[2]:raise ValueError('invalid ESP')
    v=sector(start);bytesper,per,res,nf,rootentries,small,media,oldfat,_,_,hidden,count=s.unpack_from('<HBHBHHBHHHII',v,11)
    fat,_,_,root,fs,backup=s.unpack_from('<IHHIHH',v,36)
    if (bytesper,per,nf,rootentries,small,oldfat,hidden,count)!=(512,1,2,0,0,0,start,end-start+1) or not res or not fat or v[510:]!=b'\x55\xaa' or sector(start+backup)!=v:raise ValueError('FAT32 BPB')
    info=sector(start+fs)
    if s.unpack_from('<I',info)[0]!=0x41615252 or s.unpack_from('<I',info,484)[0]!=0x61417272 or s.unpack_from('<I',info,508)[0]!=0xaa550000:raise ValueError('FSInfo')
    fa=raw[(start+res)*512:(start+res+fat)*512];fb=raw[(start+res+fat)*512:(start+res+2*fat)*512]
    if fa!=fb:raise ValueError('FAT copies')
    first=start+res+2*fat;max_cluster=end-first+2
    def chain(index, cluster_limit=1):
        seen=set();data=bytearray()
        while index<0x0ffffff8:
            if index in seen or not 2<=index<=max_cluster or index*4+4>len(fa):raise ValueError('FAT chain cycle or bounds')
            seen.add(index);data.extend(sector(first+index-2));index=s.unpack_from('<I',fa,index*4)[0]&0x0fffffff
            if len(seen)>cluster_limit:raise ValueError('chain budget')
        return bytes(data)
    def find(directory,name,isdir):
        for i in range(0,len(directory),32):
            e=directory[i:i+32]
            if not e[0]:break
            if e[:11]==name and bool(e[11]&0x10)==isdir:
                return (s.unpack_from('<H',e,20)[0]<<16)|s.unpack_from('<H',e,26)[0],s.unpack_from('<I',e,28)[0]
        raise ValueError('missing EFI path')
    efi_dir,_=find(chain(root),b'EFI        ',True);boot_dir,_=find(chain(efi_dir),b'BOOT       ',True);file,size=find(chain(boot_dir),b'BOOTX64 EFI',False)
    if size!=len(expected_efi):raise ValueError("EFI size mismatch")
    count=(size+511)//512;payload=chain(file,count)
    if len(payload)!=count*512 or any(payload[size:]):raise ValueError("noncanonical EFI chain/padding")
    data=payload[:size]
    if data!=expected_efi:raise ValueError('EFI payload mismatch')
    return {'protective_mbr':True,'primary_backup_gpt_crc':True,'fat32_mirrors':True,'efi_path':'EFI/BOOT/BOOTX64.EFI','efi_payload_sha256':sha(data),'disk_bytes':len(raw),'status':'passed format checks only'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('efi',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.efi.read_bytes(),a.output),indent=2))
