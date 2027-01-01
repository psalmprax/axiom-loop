# R16 native display resize candidate
Parent: verified R15 tree f81da04f5c9ea77c5b6cfcad381a66ef31ce88b4.
R15 boots a firmware-selected framebuffer but does not support live mode changes.
R16 adds a bounded SVGA-II single-display driver and an allowlisted VMware Tools
display negotiation subset. Standard VGA remains on the existing GOP path.
The VMware virtual device must expose a compatible PCI ID, enabled BARs, validated
apertures outside EFI RAM, and a read-back-confirmed 32-bit mode. Invalid
dimensions, unknown RPCs, multiple monitors, unsupported framebuffer mappings
and devices are refused. No arbitrary host command execution, file transfer,
clipboard, or network access is enabled by this driver.

## How to use
Extract the VM ZIP in its own folder, open NEXUS-KERNEL.vmx and power it on.
When System & Network reports the VMware display channel registered, enlarge
the VMware window or click full screen. If the hypervisor does not dispatch
a supported request, native Terminal commands `display info` and
`display 1920 1080` are available on an admitted SVGA-II device. Lower or higher
single-monitor dimensions (640x480 through 3840x2160) are subject to the device's
actual capacity and exact mode readback. Aspect ratio is preserved; non-16:9
displays may have small internal bars. F11 is an internal workspace toggle.
Use the serial file nexus-serial.log to see actual NX16:HOST_REQUEST and
NX16:RESIZED markers. No reboot is needed for an admitted change.

## Scope of verification
Local codec tests exercise 21,323 cases across physical mode bounds and
mocked high-/low-bandwidth message transactions. Actual QEMU SVGA-II tests
are a separate hosted acceptance gate, not evidence that VMware Workstation's
proprietary host actually delivers TCLO messages. No actual VMware host is
available on the build runner.

Protocol references (independently implemented driver, no dependency on
Linux/X11 or binary VMware Tools):
- https://github.com/qemu/qemu/blob/v8.2.0/hw/display/vmware_vga.c
- https://github.com/vmware/open-vm-tools/blob/master/open-vm-tools/lib/message/message.c
- https://github.com/vmware/open-vm-tools/blob/master/open-vm-tools/lib/rpcIn/rpcin.c
- https://github.com/vmware/open-vm-tools/blob/master/open-vm-tools/services/vmtoolsd/toolsRpc.c
- https://github.com/vmware/open-vm-tools/blob/master/open-vm-tools/services/plugins/resolutionKMS/resolutionKMS.c
