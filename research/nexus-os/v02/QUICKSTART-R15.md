# NEXUS-QOS R15: Getting started in VMware

R15 directly responds to a user's real R14 VMware Workstation Player test:
a 1024×576 desktop with black surrounding space, unclear Science Studio
actions and no network adapter/status. The screenshot demonstrated a real
R14 VMware boot, but did not demonstrate general VMware compatibility,
a dynamic framebuffer driver, or network access.

## Use the VM safely

1. Extract the R15 VM package into a **new folder**. Do not overwrite your
   R14 virtual state disk or copy individual disk components into a running VM.
2. Open **NEXUS-KERNEL.vmx** in VMware Workstation/Player and power on.
3. On the Welcome screen, choose one of the four executable cards:
   **Discover an equation**, **Run a quantum demo**, **Browse your files**,
   or **System & network**.
4. To check the actual selected video mode, open System & Network.
   The VMware full-screen toolbar is distinct from the guest's F11 workspace
   toggle and per-window maximize button.

## Display

The old firmware mode selection overvalued exact 16:9 aspect ratio even when
that meant discarding a substantially larger usable GOP mode. R15 chooses by
usable canvas area, prefers a supported 1920×1080 mode, and tries other
validated modes if a mode set or framebuffer mapping fails. The VMX now
requests a larger SVGA envelope (up to 3840×2160) and 64 MiB video memory.

These changes do **not** create VMware Tools or a live SVGA mode-setting
driver. Actual VMware firmware determines the modes available at boot. If the
guest still shows a small mode, report the framebuffer width/height displayed
in System & Network and the VMware Display settings. Enlarging the VMware
window does not necessarily change guest resolution. See DISPLAY-R15.md for
the mode-selection proof scope.

## First scientific experiment

Open **Discover an equation** on the Welcome screen. Science Studio now
exposes native polynomial, recurrence and conic discovery, with example
observations, editable command input, exact full coefficients/equations,
held-out validation, save and replay. Run a built-in example before editing
the input. The first TRAIN observations are used to find the hypothesis; the
rest are checked independently. A failed check is a refusal, never a fake fit.

The **Recursive search** section compares the supported sequence model
families natively. Broader cross-repository SCIENTIA-X/GEO/GTC exploration
still requires the host campaign adapter. The UI distinguishes native
selection/replay from host-only research instead of claiming an autonomous
general theorem prover.

## Quantum demo and files

The Welcome **Run a quantum demo** card executes a known exact bounded
Grover search on four items, then shows the actual success probability
receipt. It uses the R13 optimized implementation preserved in R14.
Other supported algorithms remain accessible through Terminal:

    algorithms
    algo opt-grover 2 1 1 3
    algo-result 3
    math-discoveries
    math-discover poly 4 3 6 11 18 27 38
    math-save /my-proof.nq
    run /my-proof.nq

Files is the guest's own file-based workspace. It does not automatically
mount your Windows host filesystem. Save a hypothesis to the virtual state
disk if you want to recover it after reboot.

## Network and wireless

R14's shipped VM explicitly disabled its Ethernet device. R15 requests a
single E1000 virtual adapter with VMware NAT and start-connected enabled.
The desktop's network badge and **System & Network** window show actual
PCI adapter identity, safe observed link state and MAC address when
available. Click the badge to refresh; **netinfo** is the equivalent
read-only terminal query.

A VMware guest normally sees a virtual **wired Ethernet** adapter even if
the Windows host uses Wi-Fi. Seeing a virtual link does not establish an IP
address, DHCP, DNS, a browser connection or Internet access. No guest Wi-Fi
SSID scanning/association, arbitrary external packets or general network
stack is claimed by this release. The active parity network laboratory is
restricted to explicitly configured isolated QEMU emulator fixtures and
refuses generic devices. The user can test whether VMware reports an E1000
adapter; real VMware traffic remains a separate future validation.

## What this OS is and is not

NEXUS-QOS is a small experimental native x86-64 OS with a bounded classical
quantum simulator and mathematical services. Its compact package is not
evidence of conventional Linux/Windows application compatibility, arbitrary
coherent millions-of-qubit simulation, physical QPU access or general
mathematical discovery. This release adds usability to the actual research
functions, not a fictional office suite or browser.
