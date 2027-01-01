# R15 boot display and VMware package

## Root cause and correction

A guest display using the old mode-selection rule can be unexpectedly small.
The rule awarded every exact 16:9 mode a large fixed bonus and excluded
firmware modes taller than 1080 pixels. For example, 1024×576 beat 1366×768 or
1280×800 simply because the former had an exact aspect ratio; 1600×1200 was
not eligible at all. The hypervisor then centers the smaller guest display,
giving the appearance of an unusably small desktop.

The R15 kernel does not assume the VMX's maximum resolution is an actual
firmware mode. It asks GOP for its advertised modes, validates their
pixel format and pitch, and ranks the actual usable, aspect-preserving
viewport of the 1920×1080 compositor. The target remains FHD: equally detailed
higher-resolution modes offer no new canvas information, so the smaller
physical framebuffer is preferred to reduce redraw cost and avoid oversized
guest consoles. Larger modes are eligible when FHD is unavailable, up to
3840×2160 within the validated framebuffer budget.

The kernel tries every eligible mode in ranked order, re-reads the active
mode and framebuffer after each SetMode, refuses unsupported or unmapped
framebuffers, and restores/revalidates the original firmware mode if necessary.
It never calls GOP after ExitBootServices. The existing aspect-preserving
desktop, pointer transformation, and NX02:GOP receipt are unchanged.

## VMware Workstation/Player package

Power off the prior VM (not merely suspend), extract the new package into a
new directory, and open the new NEXUS-KERNEL.vmx. The packaged VMX requests:

- 3840×2160 maximum SVGA dimensions, with 64 MiB video memory;
- one standard virtual Ethernet adapter (E1000) connected using NAT;
- separate native EFI boot and checkpoint disks.

Display settings may be inspected in VMware's VM settings while the guest is
powered off. The maximum setting is a capability limit, not a command that
forces the guest to use that resolution. Try full-screen mode after booting.
If the guest remains small, inspect `nexus-serial.log`. There is no VMware
Tools guest service, VMware SVGA live mode driver, or arbitrary post-boot
autofit in this kernel. Resizing the Workstation window cannot itself
change the native framebuffer. Guest display scaling or stretch options
vary with host and Workstation version. NAT likewise presents an Ethernet
device, not direct control of the host Wi-Fi adapter.

Authoritative background: the VMware Workstation Player for Windows
[15.0 display settings guide](https://sw5-prod-media-files.s3.eu-central-1.amazonaws.com/media/pdf/3d/31/4a/workstation-player-15-windows-user-guide.pdf#page=57)
explains maximum monitor dimensions and guest display scaling. The VMware
[Workstation Pro 15.0 autofit guidance](https://sw5-prod-media-files.s3.eu-central-1.amazonaws.com/media/pdf/25/0e/0e/workstation-pro-15-user-guide.pdf#page=126)
describes the VMware Tools dependency for changing guest resolution. The
[HashiCorp VMware Builder specification](https://developer.hashicorp.com/packer/integrations/vmware/vmware/latest/components/builder/iso)
documents NAT and E1000 as desktop hypervisor configuration choices.

## Serial receipt

All fields are numeric except the marker:

- `NX15:GOP_COUNT:<firmware max mode count>`
- `NX15:GOP_MODE:<index>:<width>:<height>:<pitch in pixels>:<format>:<usable-pixels score>`
- `NX15:GOP_QUERY_FAILED:<index>:<EFI status>`
- `NX15:GOP_QUERY_SHORT:<index>:<bytes>`
- `NX15:GOP_TRY:<mode>:<EFI status>:<admitted 0 or 1>`
- `NX15:GOP_FALLBACK:<original index>`
- `NX15:GOP_SELECTED:<actual index>:<width>:<height>:<pitch>:<format>:<base>:<bytes>`
- `NX15:GOP_UNAVAILABLE` when no safe framebuffer remains.

A zero score marks an ineligible mode. `NX15:GOP_ENUM_TRUNCATED` is emitted
if firmware exposes more than 256 modes, the explicit enumeration bound.
`NX02:GOP:<width>:<height>` remains for backward-compatible boot checks.

## Independent tests

From this directory:

```sh
gcc -std=c17 -O2 -Wall -Wextra -Werror -Wno-unused-function \
  -Wno-misleading-indentation -fshort-wchar kernel/test_display_gop.c -o /tmp/nx15-gop
/tmp/nx15-gop
python3 tools/test_image_v02_display.py /path/to/BOOTX64.EFI
```

The first test uses the real production selection source and UEFI structures
with mock firmware operations and a distinct numerical scoring oracle.
It covers nine complete mock scenarios and 50,000 random boundary checks.
The second constructs the actual bootable disk package from a verified EFI
input and checks every file hash, 13 key VMX settings and uniqueness of
all VMX keys. Neither mock validation nor format verification substitutes
for an actual VMware boot; the user's actual hypervisor must supply the
advertised mode and NIC results.
