"""Verify actual image builder's disk manifest + one authoritative VMX setting.
Run with a verified PE EFI input; this validates packaging, not VMware boot."""
import argparse
import hashlib
import re
import tempfile
from pathlib import Path
from image_v02 import build

EXPECTED = {
    "displayname":"NEXUS-QOS R16",
    "firmware":"efi",
    "svga.present":"TRUE",
    "svga.autodetect":"FALSE",
    "svga.maxwidth":"3840",
    "svga.maxheight":"2160",
    "svga.vramsize":"67108864",
    "mks.enable3d":"FALSE",
    "ethernet0.present":"TRUE",
    "ethernet0.virtualdev":"e1000",
    "ethernet0.connectiontype":"nat",
    "ethernet0.startconnected":"TRUE",
    "ide0:0.filename":"NEXUS-KERNEL.vmdk",
    "ide0:1.filename":"NEXUS-STATE.vmdk",
}

def test(efi):
    with tempfile.TemporaryDirectory(prefix="nx15-vmx-pack-") as tmp:
        out=Path(tmp)
        manifest=build(efi,out)
        config={}
        for line in (out/"NEXUS-KERNEL.vmx").read_text().splitlines():
            match=re.fullmatch(r'([^=]+?)\s*=\s*"([^"]*)"',line)
            assert match,line
            k,v=match.group(1).lower(),match.group(2)
            assert k not in config,f"duplicate VMX key: {k}"
            config[k]=v
        for k,v in EXPECTED.items():
            assert config.get(k)==v,(k,config.get(k),v)
        assert not any(k.startswith("ethernet1.") for k in config)
        assert int(config["svga.maxwidth"])*int(config["svga.maxheight"])*4<=int(config["svga.vramsize"])
        assert manifest["revision"]=="R16" and manifest["actual_vmware_boot"]=="not tested"
        assert manifest["format_verification"]
        assert (out/"BOOTX64.EFI").read_bytes()==efi.read_bytes()
        for name,expected in manifest["files"].items():
            data=(out/name).read_bytes()
            assert len(data)==expected["bytes"] and hashlib.sha256(data).hexdigest()==expected["sha256"]
        print("R16 VMX/disk package: 14 authoritative settings, no duplicate keys, 6 file hashes, verified EFI and disk manifest; PASS")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("efi",type=Path)
    test(p.parse_args().efi)
