# R17 network admission experiment (candidate, not a released VMware driver)

R16 remains the working default. R17 adds an **explicit QEMU-only** temporary
802.3/IPv4 network configuration experiment. It does not configure a persistent
IP address, install a route, resolve a DNS name, connect to the Internet, or
provide a browser. In particular it **does not** enable DMA on VMware or physical
hardware. Existing adapter inventory and R11 fixed-MAC calculator remain separate.

In an admitted private test VM, enter the terminal and run:

- `netinfo`: read-only PCI inventory and carrier status (not IP status).
- `netdhcp`: start one temporary DHCPv4 DISCOVER/OFFER/REQUEST/ACK exchange,
  then an ARP query for the offered local gateway.
- `netip`: report a currently valid **recorded** lease and gateway, or explain
  that none exists. The NIC DMA has already been stopped; this is not a live IP.
- `netdhcpcancel`: clear a receipt or terminate the experiment.

The command refuses unknown/physical hosts, VMware, unsupported devices,
multiple/incompletely scanned devices, non-bus-zero/non-function-zero devices,
invalid MMIO apertures, active DMA, and an unsafe teardown/quarantine. Only a
single 82540EM (8086:100e) under QEMU TCG, with assigned validated MMIO BAR and
previously inactive busmaster, can enter this candidate. DMA uses existing
bounded descriptor and buffer design, own valid unicast MAC and broadcasts,
not promiscuous mode. Generic admission is never implicit; the existing fixture
calculator still requires its old fixed-MAC policy. The backend refuses both
owners concurrently. An unsafe stop permanently prevents renewed E1000 admission
until reboot.

## Protocol scope and validation

The R17 parser covers unfragmented 20-byte IPv4 headers, UDP, case-specific
BOOTP fields, direct DHCP service (no relay) and a bounded TLV subset; correlated
transaction ID, client MAC, offered-address parameters, and selected server
IP/MAC must agree. IPv4 header checksums and nonzero UDP checksums are verified.
Zero IPv4 UDP checksum is allowed by protocol. Lease data must be sane by the
supported subnet and duration envelope. An exact gateway ARP reply is required
after a successful DHCP ACK; malformed/unsolicited responses cannot promote a
receipt. Three transmissions per phase, 6-second phase/18-second total nominal
limits, and expiry are checked against the guest 100Hz monotonic tick. DHCP and
ARP are **unauthenticated**: these checks cannot prove a peer is trusted or that
the lease is globally conflict-free. No address-conflict or renewal service is
present. There is no packet path for ordinary IP traffic.

## Evidence and gate

- Source restored from the R16 incremental backup and checked against exact
  Git tree a84c8fe115bdfa85538bb1625f50783a072f1bbb.
- Native EFI compiled/linked; R16 user.bin unchanged
  (a14a93ea2b4598ca48493033001733b3b120b6c9da1bf01f6b80e2bc0a318ce4).
- Host independent UBSan protocol test: 120 positive generic MAC transactions,
  2,041 hostile controls, 41,040 truncations, 12,000 random frames, two timer
  controls. Legacy Ethernet/ARP/IPv4/UDP and PCI inventory tests also passed.
- A dedicated GitHub Actions route `native-dhcp-r17` is prepared for an actual
  QEMU private socket Ethernet fixture: legacy default refusal, generic DORA/ARP,
  invalid packets, wrong server, NAK, timeout, and absent adapter. The ordinary
  option-ROM-enabled boot is a separate prior-DMA refusal control; diagnostic 8
  specifically identifies the existing PCI busmaster bit before any mutation.
  The positive experiment uses a powered-off QEMU fixture configured with
  `romfile=` to suppress the NIC option ROM. Actual PCI DMA state is still checked
  by the same guest admission logic. This fixture may still refuse if OVMF leaves
  the busmaster enabled; refusal is never bypassed.
- QEMU is not installed on the isolated local worker; **the native R17 real-wire
  route has not yet been executed**. A hosted pass on the exact candidate is
  required before promoting R17; firmware may leave the device DMA active, in
  which case the driver must refuse rather than take ownership unsafely.
- Actual VMware Workstation guest auto-fit and networking require distinct
  supported VMware driver/host tests. These are not inferred from QEMU tests.

This work provides a staged, bounded candidate towards guest network support,
not a new production release or proof of a functioning Internet connection.

Initial hosted wire run (commit d7063a44741529835c09da1164e237dbcde37687,
job 164819911029) passed native boot and the independent packet oracle but
failed the pre-request quiet-wire assertion. The original harness did not
retain packet capture on that failure, so firmware traffic is a hypothesis,
not an established cause. The corrected harness keeps a separate passive
pre-ExitBootServices journal, refuses all unsolicited post-EBS traffic, binds
each explicit guest started receipt to its exact transaction ID, and retains
wire captures even on failure. DMA and protocol admission are unchanged.

## Third hosted outcome and integration decision

The clean, option-ROM-disabled E1000 fixture also refused admission with
`NX17:DHCP_UNAVAILABLE:8` (prior PCI bus-master ownership) on exact
candidate 4c33e612cb9e5a77cf025011165003b81628a349, job 164823884105.
No positive native DHCP transaction was established. No DMA ownership
rule was relaxed. Source remains recoverable at this immutable commit.
The stage-targeted integration branch restores the verified R16 networking
implementation; R17 is rejected as a release candidate, not passed by
weakening its test. Actual VMware networking remains outstanding.
