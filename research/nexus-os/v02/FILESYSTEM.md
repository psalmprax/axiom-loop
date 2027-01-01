# NEXUS-QOS native bounded file service

This is an additive **Rust-first no_std flat file service**, built for the native guest but tested independently with a real file-backed block adapter. It is not FAT, ext4, a POSIX VFS, generalized hierarchical FS, multi-user access-control system or real hardware validation. No preexisting data journal or boot-media writes.

## ABI and build
Use rust/filesystem.rs either as a standalone staticlib with target x86_64-unknown-none, panic abort, no red zone, overflow checks, or as a module in the kernel Rust services crate with feature="kernel_service" (crate-level no_std/panic handler owned by enclosing kernel). The public C contract is rust/filesystem.h.

- Disk callbacks nx_fs_read_sector, nx_fs_write_sector, nx_fs_flush return 1 for completed operation or 0 on error, exact 512-byte buffers.
- **Integration prerequisite:** callbacks must verify that the target is NEXUS's dedicated data disk (not the boot disk), allow only LBAs3..36 and verify the data-disk provisioned capacity is >=37 sectors. The existing journal identity in sector0 and its records in sectors1,2 are outside filesystem ownership. Implement a real flush boundary. The caller serializes filesystem actions; an internal atomic lock rejects reentrant entry with -10.
- All pointers and buffer ranges must be validated by trusted kernel wrapper, including user-space privilege boundaries. The native ABI checks provided lengths/nulls before dereference but cannot independently establish whether arbitrary foreign addresses are mapped. Caller buffers must be valid and disjoint. No user pointer trust.
- Only absolute bytes /name, 1..31 ASCII name bytes matching [A-Za-z0-9._-], not "." or "..". No nested paths, traversal, backslashes, embedded NUL or Unicode. Case-sensitive. List uses ascending pathname bytes, no NUL terminator.
- 8 files, each 0..960 arbitrary binary bytes. Empty file distinct from nonexistent file. create refuses an existing pathname; write requires existing file and replaces entire contents; rename refuses overwrite but same pathname is a successful no-op. No permissions model or concurrent editing semantics beyond serialized calls.
- Mutation success 1. Read/list successes are number of bytes, including zero for an empty file. Errors are -1 invalid, -2 unformatted, -3 corrupt/nonvirgin formatting refused, -4 I/O, -5 missing file/index, -6 exists, -7 full, -8 insufficient output buffer, -9 not mounted, -10 busy, -11 sequence exhausted. No data output on failure. Following an I/O failure during a commit, remount before retrying; failure may occur **after** durable commit and old or new version may be recovered.

## Deterministic disjoint disk format (little endian)

| Sector | Content |
| -- | -- |
|0–2| Existing journal, never accessed by filesystem Rust code |
|3| Bank A header |
|4–19| Bank A data (8192 bytes) |
|20| Bank B header |
|21–36| Bank B data (8192 bytes) |
|37+| Outside filesystem region |

Header layout (512 bytes): bytes0..7 magic NXFSv001; 8..11 version1; 12..15 bank index (0/1); 16..23 monotonically increasing generation (1-based; (generation-1)%2 equals bank index); 24..27 payload length8192; 28..31 CRC32 of payload; 32..35 CRC32 of whole header with this field zero; 36..511 all zero. CRC32 is standard reflected IEEE polynomial0xedb88320, not cryptographic authentication.

8 fixed records of1024 bytes each: byte0 name length (0 unused); byte1 zero; bytes2..3 data size uint16; bytes4..34 name (zero padded); bytes35..63 zero; bytes64..1023 data (zero padded). Entire unused records must be zero; nonempty slots contiguous and strictly sorted by name. Decode checks every reserved/padding byte, ordering and uniqueness, sizes, path grammar, both CRCs and generation parity. This guards accidental corruption and malformed layout, not intentional adversarial tampering with recomputed checksums.

On mount, read both full banks, refuse any disk I/O error, check all structure and CRCs, select highest valid generation. One valid bank can recover after damage to the other, including rollback to previous complete snapshot. If both regions are entirely zero return UNFORMATTED; otherwise two invalid banks return CORRUPT and **format refuses**. Explicit format only initializes a pristine all-zero dedicated region. Formatting a live/nonvirgin region never overwrites it.

On changes, canonicalize inactive snapshot, fully write its 16 data sectors, flush, publish the header last, flush, verify entire header/data readback byte-for-byte, then adopt new state. Old bank remains intact during write. Each ordinary commit uses 17 writes and two flush callbacks. Failed reads/writes/flushes deny acceptance and force remount. Acknowledged durability is conditional on the underlying block adapter honoring flush and sector semantics; CRC is finite and cannot guarantee rejection of all arbitrary errors. Actual power-loss behavior and physical storage qualification remain outside the tests.

## Independent host reproduction
From v02 directory, using Rust1.85+ and gcc; build into an isolated directory:

    mkdir -p /tmp/nxfs-check
    rustc --edition=2021 --test -C opt-level=3 -C overflow-checks=yes rust/filesystem.rs -o /tmp/nxfs-check/unit
    /tmp/nxfs-check/unit --nocapture
    rustc --edition=2021 --crate-type staticlib -C opt-level=3 -C overflow-checks=yes rust/filesystem.rs -o /tmp/nxfs-check/host.a
    gcc -O2 -Wall -Wextra -Werror -Wno-misleading-indentation tests/filesystem_host.c /tmp/nxfs-check/host.a -lpthread -ldl -lm -o /tmp/nxfs-check/host
    python3 tools/filesystem_reference.py /tmp/nxfs-check/host --output /tmp/nxfs-check/receipt.json
    rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=s -C panic=abort -C code-model=small -C relocation-model=pic -C no-redzone=yes -C overflow-checks=yes rust/filesystem.rs -o /tmp/nxfs-check/guest.a

Host C callbacks use pread/pwrite/fsync on temporary **ordinary files only**. The Python oracle checks independent zlib CRC32, header and record serialization, byte-preservation outside provisioned region and reference dictionary operations. It launches real separate native processes, thereby clearing global Rust state across each operation, rather than pretending a same-process reinitialization is a restart.

Recorded evidence: 2 unit tests, 512 randomized exact CRC comparisons; 480 independent randomized CRUD/list operations at two seeds; 846 native process invocations. 70 I/O-failure cuts, 36 actual process-exit cuts, 17 torn sector write cuts, all remounted to a complete old/new state; 6 malformed single-bank controls recovered the other bank. Both-bank invalid and dirty virgin refused without destructive reformat. Adjacent journal/suffix sentinels unchanged throughout. Actual hardware sudden power loss not tested.

## Optimization controls
Identical logical file writes bypass COW commit entirely. In a separate fresh 64-write repeated-content panel, actual written sectors=0 and flushes=0 instead of 1088 sectors and 128 flushes for unconditional full-snapshot writes. Raw disk bytes preserved exactly. 31 successful no-op writes in the random panel avoided 527 additional sectors. This is I/O reduction only; it does not claim an arbitrary filesystem throughput increase. CRC table generation at compile time costs 1KiB static data and agrees exactly with bitwise reference over 512 independent random prefixes. Representative measured host time was 40.38ms bitwise versus13.99ms table over 4MiB (~2.89x); host timing and cache/compiler effects differ from guest. No measured quantum-computation speedup.

Limitations: 16KiB static workspace, dense full-snapshot COW changes; no hierarchical path namespace, large file allocation, caching, resizable volume, access control, secure deletion, format recovery after both banks fail, hostile storage authentication, nor general VFS. Guest ATA integration, boot-to-boot UI operation and kernel ABI access validation must be tested separately by the OS integration track.
