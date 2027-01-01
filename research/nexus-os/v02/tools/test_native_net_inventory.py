"""Actual C read-only native PCI classifier against independent synthetic bus tables."""
import ctypes as C,json,sys
from pathlib import Path
class Inventory(C.Structure):
    _fields_=[(x,C.c_uint32) for x in ('version','devices','adapter','link','driver','flags')]+[
        ('vendor',C.c_uint16),('device',C.c_uint16),('mac',C.c_uint8*6),('bus',C.c_uint8),
        ('slot',C.c_uint8),('function',C.c_uint8),('subclass',C.c_uint8),('io_base',C.c_uint16),('mmio_base',C.c_uint32)]
PCI=C.CFUNCTYPE(C.c_uint32,C.c_uint8,C.c_uint8,C.c_uint8,C.c_uint8,C.c_void_p)
class Bus:
    def __init__(self):self.reg={};self.calls=0
    def add(self,b,d,f,vendor,dev,cls=2,sub=0,header=0,bars=(),multif=False):
        self.reg[b,d,f,0]=(dev<<16)|vendor
        self.reg[b,d,f,8]=(cls<<24)|(sub<<16)
        self.reg[b,d,f,12]=((header|(128 if multif else 0))<<16)
        for i,k in enumerate(bars):self.reg[b,d,f,0x10+4*i]=k
        return self
    def bridge(self,b,d,secondary,sub=None):
        self.add(b,d,0,0x1234,0xabcd,cls=6,sub=4,header=1)
        self.reg[b,d,0,0x18]=b|(secondary<<8)|((secondary if sub is None else sub)<<16)
        return self
    def read(self,b,d,f,r,ctx):
        self.calls+=1
        return self.reg.get((b,d,f,r),0xffffffff if r==0 else 0)
def run(lib,out):
    a=C.CDLL(str(lib.resolve()))
    a.nx_net_inventory_with.argtypes=[C.POINTER(Inventory),PCI,C.c_void_p];a.nx_net_inventory_with.restype=C.c_int
    a.nx_net_inventory.argtypes=[C.POINTER(Inventory)];a.nx_net_inventory.restype=C.c_int
    cases=[]
    def check(label,b,expected,mmio=0):
        x=Inventory();C.memset(C.byref(x),0xff,C.sizeof(x))
        cb=PCI(b.read)
        assert a.nx_net_inventory_with(C.byref(x),cb,None)==1
        actual=(x.devices,x.adapter,x.flags,x.vendor,x.device,x.bus,x.slot,x.function,x.subclass,x.io_base)
        assert actual==expected and x.mmio_base==mmio,(label,actual,expected,x.mmio_base,mmio)
        assert (x.version,x.link,x.driver,bytes(x.mac))==(1,0,0,b'\0'*6)
        assert b.calls<=32*32*8*4+32*32,(label,b.calls)
        cases.append({'label':label,'fields':list(actual)+[x.mmio_base],'config_reads':b.calls})
    check('absent',Bus(),(0,0,0,0,0,0,0,0,0,0))
    check('rtl8139',Bus().add(0,3,0,0x10ec,0x8139,bars=(0xc001,)),(1,1,4,0x10ec,0x8139,0,3,0,0,0xc000))
    check('qemu_e1000',Bus().add(0,4,0,0x8086,0x100e,bars=(0xf0000000,0xd001)),(1,2,12,0x8086,0x100e,0,4,0,0,0xd000),0xf0000000)
    check('vmware_e1000',Bus().add(0,6,0,0x8086,0x100f,bars=(0xf1000000,0xc101)),(1,2,12,0x8086,0x100f,0,6,0,0,0xc100),0xf1000000)
    check('vmware_e1000_mmio_only',Bus().add(0,6,0,0x8086,0x100f,bars=(0xf1000000,)),(1,2,8,0x8086,0x100f,0,6,0,0,0),0xf1000000)
    check('e1000e_unimplemented',Bus().add(0,4,0,0x8086,0x10d3,bars=(0xf0000000,0xd001)),(1,2,0,0x8086,0x10d3,0,4,0,0,0))
    check('vmxnet3_unimplemented',Bus().add(0,5,0,0x15ad,0x07b0,bars=(0xf0000000,)),(1,3,0,0x15ad,0x07b0,0,5,0,0,0))
    check('virtio_unimplemented',Bus().add(0,7,0,0x1af4,0x1000,bars=(0xc001,)),(1,4,0,0x1af4,0x1000,0,7,0,0,0))
    check('other_network_not_wifi',Bus().add(0,7,0,0x8086,0xabcd,sub=0x80),(1,5,0,0x8086,0xabcd,0,7,0,0x80,0))
    check('not_a_network_class',Bus().add(0,4,0,0x8086,0x100e,cls=1),(0,0,0,0,0,0,0,0,0,0))
    check('invalid_vendor_absent',Bus().add(0,4,0,0,0x100e),(0,0,0,0,0,0,0,0,0,0))
    check('rtl_misaligned_bar',Bus().add(0,4,0,0x10ec,0x8139,bars=(0xc081,)),(1,1,0,0x10ec,0x8139,0,4,0,0,0))
    check('e1000_invalid_bar',Bus().add(0,4,0,0x8086,0x100e,bars=(0x10001,)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    check('e1000_ambiguous_io_bar',Bus().add(0,4,0,0x8086,0x100e,bars=(0xe001,0xd001)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    check('64bit_bar_upper_is_not_io',Bus().add(0,4,0,0x8086,0x100e,bars=(0,0xf0000004,0xd001,0xe001)),(1,2,4,0x8086,0x100e,0,4,0,0,0xe000))
    check('e1000_mmio_unaligned',Bus().add(0,4,0,0x8086,0x100e,bars=(0xf0010000,)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    check('e1000_mmio_below_hole',Bus().add(0,4,0,0x8086,0x100e,bars=(0x40000000,)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    check('e1000_mmio_64bit_above_4g',Bus().add(0,4,0,0x8086,0x100e,bars=(0xf0000004,1)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    check('e1000_mmio_64bit_inside_4g',Bus().add(0,4,0,0x8086,0x100e,bars=(0xf0000004,0,0xd001)),(1,2,12,0x8086,0x100e,0,4,0,0,0xd000),0xf0000000)
    check('bridge_multifunction',Bus().bridge(0,1,11).add(11,3,0,0x1234,0x8888,cls=1,multif=True).add(11,3,5,0x8086,0x100f,bars=(0xe001,)),(1,2,4,0x8086,0x100f,11,3,5,0,0xe000))
    check('two_adapters_prefer_known',Bus().add(0,2,0,0x1af4,0x1000).add(0,4,0,0x8086,0x100e,bars=(0xc001,)),(2,2,4,0x8086,0x100e,0,4,0,0,0xc000))
    check('malformed_bridge_refused',Bus().bridge(0,1,8,7).add(8,3,0,0x8086,0x100e,bars=(0xe001,)),(0,0,0,0,0,0,0,0,0,0))
    check('cyclic_bridge_bounded',Bus().bridge(0,1,8).bridge(8,1,8).add(8,3,0,0x8086,0x100f,bars=(0xe001,)),(1,2,4,0x8086,0x100f,8,3,0,0,0xe000))
    # No arbitrary BAR sizing or use on bridge headers.
    check('network_nonstandard_header',Bus().add(0,4,0,0x8086,0x100e,header=1,bars=(0xc001,)),(1,2,0,0x8086,0x100e,0,4,0,0,0))
    b=Bus()
    for i in range(32):b.bridge(0,i,i+1)
    b.add(32,3,0,0x8086,0x100e,bars=(0xe001,))
    check('bounded_bus_scan_marks_incomplete',b,(0,0,1,0,0,0,0,0,0,0))
    # Host stub never turns the host's physical NIC into guest inventory.
    x=Inventory();C.memset(C.byref(x),0xff,C.sizeof(x));assert a.nx_net_inventory(C.byref(x))==1 and x.version==1 and x.devices==0 and not x.flags and not x.io_base and not x.mmio_base
    assert a.nx_net_inventory(None)==0 and a.nx_net_inventory_with(None,PCI(Bus().read),None)==0
    out.write_text(json.dumps({'status':'passed','actual_c_classifier_cases':len(cases),'host_controls':3,'cases':cases,
       'scope':'read-only simulated PCI configuration oracle; real device status/transport requires guest boot'},indent=2)+'\n')
    print(f'R15 read-only PCI network inventory pass: {len(cases)} cases, 3 host controls')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
