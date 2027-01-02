# R11 separate extent volume NXFSv003

R9 LBAs3–36 and R10 LBAs37–166 retain their exact on-disk layouts. Task
persistence owns 167–1023. R11 owns only inclusive LBAs1024–33857 on a
dedicated 32MiB virtual data image; kernel must provide separate
range-checked read/write/flush callbacks and verify disk identity. No implicit
format. No physical media experiments, host filesystem grants or migration.

## Bounded interface
128 entries total (file/directories, implicit root), 65,536 bytes/file,
80-byte maximum absolute ASCII path. Directory parents required, no '..',
empty components, links, or reserved '.nexus-opt' component. Atomic
subtree rename; nonempty directory deletion refused. Direct child listing
sorted, no NUL terminator. Existing stat v1 layout (56 bytes, LE) with
generation, size, CRC, directory bit and SHA256 content. Usage 24 LE bytes:
version, used entries, max entries, total file bytes, max file bytes,
staging active (all u32). CRC and SHA record data identity, not authorization.

Chunk read cap4096, offset <=size, return requested available bytes,
expected generation0 for unguarded reads or exact nonzero generation
otherwise. The whole live extent is checked against metadata CRC and
SHA256 on each read before returning any bytes. Stat reports verified
mounted metadata; external media mutation after mount is detected by read.
Direct create/write data limited to4096; write requires exact current
generation. Large file stage_begin specifies exact bytes, create/replace,
current generation, returns monotone boot-local token. Stage_write
accepts arbitrary order disjoint chunks up to4096; any overlap refused
without partial update. Stage_commit requires every byte covered and unchanged
generation, only then publishes complete file. Stage_abort clears volatile
stage; remount clears stage. Only one staging transaction at once. Zero-size
files supported. No mutation to disk until commit. On I/O failure mount
invalidated; caller must remount. Incomplete=-17, duplicate=-18, existing
negative statuses consistent R10/R9. Trusted kernel validates pointers.

## Disk format
Two 33-sector metadata banks at 1024 and1057. Header 512 bytes, magic
NXFSv003, version3, bank index, u64 seq, payload length16384, payload CRC,
header CRC, zero padding. Each metadata payload consists of 128 fixed
128-byte records; row index is also extent index. Record fields:
pathlen u8, directory flag u8, extent bank u8, reserved u8, size LE u32,
CRC32 LE u32, reserved LE u32, path80 bytes zero padded (offset16),
SHA256 bytes32 at offset96. Empty records all zeros. Metadata not sorted;
direct listing sorts by index search over canonical paths.
Each slot owns two 128-sector (64KiB) payload extents, beginning LBA1090.
Extent(slot,bank)=1090+256*slot+128*bank. Only used sectors written;
partial final sector zero padded. No secure deletion claim.

Publication: write inactive file extent, flush and readback exact; write
inactive metadata payload, flush, publish header, flush and readback.
Any operation failure before metadata publication leaves current graph
unchanged. Prior generation may reference overwritten inactive extent:
mount validates both metadata banks AND every referenced extent before
selecting highest valid generation. At least the incumbent remains valid
through each admitted mutation until a new metadata bank commits;
simulated I/O cuts tested. External simultaneous corruption may leave no
valid bank; refuse mount and never destructive reformat. Explicit virgin
format checks metadata AND all data extents zero (32,768 reads) to avoid
silent loss if headers destroyed. Full 64KiB replacement requires161
sector writes (128 data +33 metadata) and3 flushes; directory operations
33 writes and2 flushes. Static BSS: two metadata buffers each16KiB,
two 64KiB data buffers, 8KiB coverage; no 64KiB stack objects.

## Reproducible tests
From this directory:
    python filesystem3_reference.py --host filesystem3-host \
        --r9 ../../nexus-r9/os/filesystem-host \
        --r10 ../../nexus-r10/os/filesystem2-host --out filesystem3-receipt.json

Native host and freestanding no_std x86_64 builds passed. Reference test
uses stdlib SHA256/CRC, independent raw-sector parser, real prior native
FS binaries to validate preservation, randomized large-file staged
roundtrips, negative controls and crash cuts. Exact scope in receipt.

Limits: no inode sharing, append-only stream or arbitrary POSIX semantics;
copy-on-write fixed extent footprint ~16MiB; mount checks active extent data
for both metadata banks; full file validation per chunk may amplify reads,
especially QEMU. No claim storage or latency benchmark advantage over
commercial OS. No physical-media durability guarantee.
