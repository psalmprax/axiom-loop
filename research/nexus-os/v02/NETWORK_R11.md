# R11 native isolated Ethernet and verified UDP computation

R10 uses a serial COM2 host bridge. R11 adds an independent **actual emulated
PCI Ethernet adapter**, with a native guest-side polled RTL8139 DMA driver,
Ethernet frame construction/parsing, ARP, IPv4 and checksummed UDP application
datagrams. This is a bounded private two-endpoint laboratory transport;
it is not a general TCP/IP stack, a network browser, an Internet gateway,
a production security protocol or a physical network driver.

The native binary permits device register writes only when CPUID identifies
the QEMU TCG hypervisor signature, exactly one matching PCI function0 on
bus0 reports Realtek 10ec:8139 class0200 and an admitted aligned I/O BAR,
and the device MAC equals the explicitly configured fixture
52:54:00:11:22:33. The driver initializes that NIC only after a user
request; no driver is started at boot. It uses dedicated statically
allocated low-identity-mapped RX/TX DMA buffers, validates all received
record lengths, limits each poll to four frames, restores the PCI command
after stopping/resetting the NIC, and never enables promiscuous mode.
The normal VM has no network device and the command refuses there; no
physical device probing/writes are admitted.

## Local laboratory protocol

Guest 10.42.0.2 (MAC 52:54:00:11:22:33), host 10.42.0.1
(MAC 52:54:00:aa:bb:01), guest UDP source port42425, host port42424.
No DHCP, routing, arbitrary destination, file read/write, shell execution,
or external endpoints. ARP validates hardware/protocol address and MAC
binding. IPv4 only 20-byte header/no fragmentation, fixed src/dst, header
checksum; UDP exact length and nonzero verified checksum. The application
record contains version, operation, monotone request identity, n, mask,
claim and CRC32. CRC32/checksums are **not authentication**. All results
independently verified by an exact mathematical prefix count inside
the guest; a CRC-valid false answer is refused. Unrelated or corrupted
frames ignored within a fixed overall deadline. A stale response never
becomes the current result. The host fixture has no forwarding capability.

Native terminal:

- `netcalc 10003 91`: number of i in [0,10003) with odd masked Hamming
  parity. The host produces 5,001, and the guest validates independently.
- `netstatus`: last request state and exact receipt if verified.

For the actual emulator test, a Unix stream socketpair is passed to the
QEMU socket netdev and explicit RTL8139 virtual NIC; no external socket,
host NIC, NAT, LAN or Internet connection is created. The socketpair
carries raw Ethernet length-prefixed QEMU messages, not an emulated
serial bridge. The host fixture replies to ARP and UDP using independent
Python Internet checksum and brute parity count. The test exercises valid,
CRC-valid mathematically wrong, valid stale then correct, corrupt checksum
then valid, timeout, RX ring wrap (104 received ignored UDP frames), next
fresh recovery; it also cold-boots a normal offline VM and checks the
device refusal. Host tests and native QEMU acceptance must both pass
before release.

## Reproduction and limits

```sh
gcc -DNX_NET_HOST -std=c17 -O2 -Wall -Wextra -Werror -Wno-misleading-indentation \
  -fPIC -shared -fsanitize=undefined kernel/native_net.c -o libnative_net.so
python tools/test_native_net.py libnative_net.so net-reference.json
python tools/boot_native_net.py /path/to/NEXUS-KERNEL-flat.vmdk \
  /path/to/NEXUS-STATE-flat.vmdk evidence
```

The independent linked C host panel checks 500 checksum vectors,
240 mathematical request/response cases and direct C packet construction,
3,840 hostile/unrelated frames,240 malformed ARP replies, unchanged
out on refusals, bounded busy/invalid input and an actual Unix socketpair
exchange. The native driver is deliberately separate from the C mock test.
Physical DMA, external hardware, TCP/IPv6, general sockets API, DNS/TLS,
security-audited driver and actual VMware execution remain unverified.

Primary register/transport references (implementation independently authored):
- [QEMU RTL8139 implementation](https://github.com/qemu/qemu/blob/master/hw/net/rtl8139.c)
- [Linux RTL8139 register definitions](https://github.com/torvalds/linux/blob/master/drivers/net/ethernet/realtek/8139too.c)
- [QEMU socket network backend invocation](https://www.qemu.org/docs/master/system/invocation.html)
