"""Build verified boot disk with a dedicated, separately writable checkpoint disk."""
import argparse,hashlib,importlib.util,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('v01_image',HERE.parents[1]/'image.py');v01=importlib.util.module_from_spec(spec);spec.loader.exec_module(v01)
DISK_MAGIC=0x324b53494458534e
IDENTITY=0x825c6236a21338d2

def build(efi,out):
    m=v01.build(efi.read_bytes(),out,payload_limit=8*1024*1024)
    checkpoint=bytearray(32*1024*1024);struct.pack_into('<QQQ',checkpoint,0,DISK_MAGIC,IDENTITY,2)
    flat=out/'NEXUS-STATE-flat.vmdk';flat.write_bytes(checkpoint)
    desc=out/'NEXUS-STATE.vmdk';desc.write_text('# Disk DescriptorFile\nversion=1\nencoding="UTF-8"\nCID='+hashlib.sha256(checkpoint).hexdigest()[:8]+'\nparentCID=ffffffff\ncreateType="monolithicFlat"\n\n# Extent description\nRW 65536 FLAT "NEXUS-STATE-flat.vmdk" 0\n\n# The Disk Data Base\n#DDB\nddb.adapterType = "ide"\nddb.geometry.cylinders = "65"\nddb.geometry.heads = "16"\nddb.geometry.sectors = "63"\nddb.virtualHWVersion = "16"\n')
    vm=out/'NEXUS-KERNEL.vmx';s=vm.read_text().replace('NEXUS-KERNEL 0.1','NEXUS-QOS R13');s+='svga.autodetect = "FALSE"\nsvga.maxWidth = "1920"\nsvga.maxHeight = "1080"\nsvga.vramSize = "67108864"\n';s+='ide0:1.present = "TRUE"\nide0:1.fileName = "NEXUS-STATE.vmdk"\nide0:1.deviceType = "disk"\n';vm.write_text(s)
    m.update({'revision':'R13','scope':'bounded isolated file-loaded NEXUS-Q, Rust flat, bounded hierarchical and R11 staged 64KiB stream volumes, bounded classical/control/objective parser and exact dynamic measurement/feedback, native structured terminal factorization, native FHD window shell and scientific studio; native exact parameter/matrix, user atomic copy/stat/snapshot, read-only virtual PCI inventory, declared gate-set policy, two-slot durable dynamic isolated ring3 jobs with full cold semantic replay, exact categorical and source-defined Clifford circuit QEC model checker, optional host COM2 verified transport, optional isolated QEMU RTL8139 verified parity fixture; seven bounded native NEXUS-Q algorithm services with seven explicit R13 challengers; not full V4/CPython/physical QPU','graphics':'prefers 1920x1080 firmware GOP, native desktop wallpaper/dock/launcher/app windows; letterboxes smaller modes; not a dynamic-resize driver','checkpoint_disk':'separate primary IDE slave; sector 0 identity; journal sectors 1/2; Rust flat FS banks 3..36; R10 hierarchical banks 37..166; R11 durable jobs 167..200; R11 128-entry streaming volume1024..33857 (explicit virgin format only)','efi_payload_budget_bytes':8*1024*1024,'actual_vmware_boot':'not tested'})
    for p in (vm,flat,desc):m['files'][p.name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('efi',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.efi,a.output),indent=2))
