# NEXUS-QOS R10 independent hierarchical volume

This additive module does not migrate or overwrite the R9 flat volume. It uses
a separate explicitly formatted partition (inclusive LBAs 37–166) on a
dedicated virtual data image at least 167 sectors long. R9 remains at LBAs
3–36, including its protected optimizer file. Kernel supplies separate
range-checked read/write/flush callbacks; boot may mount but must not format
automatically. No physical media experiments are needed.

## Contracts

- 32 occupied records total (files and directories); root is implicit.
- Absolute ASCII paths 1–59 bytes, components restricted to alphanumeric,
  underscore, dot, hyphen; prohibit '.', '..', empty components and
  '.nexus-opt' anywhere. Parent directory must exist. No links, mounting
  arbitrary host locations, or recursive deletion.
- File payload is 0–960 bytes; explicit length, raw bytes. Directories have zero
  payload and cannot be read or written. Directory removal requires empty dir.
- No-overwrite file/tree rename commits the entire subtree as one transaction;
  ancestor moves, path overflow, collisions and malformed parents refused.
- Guarded write checks volume generation and content SHA-256 inside lock before
  mutation. SHA-256 is content identity, not authorization/authentication.
- Directory listing at sorted index returns absolute child's bytes, no NUL;
  stat is 56 LE bytes: version u32=1, length u32, generation u64, crc32 u32,
  flags u32 (bit0 directory), SHA256 of content. Root has directory flag=1,
  zero length and hash of empty bytes.
- Standard R9 statuses retained, -12 stale, -13 reserved, -14 not directory,
  -15 is directory, -16 nonempty directory. Write/create/delete/mkdir/rename
  return 1, read/list/stat byte count; failed operations do not write output.
- Trusted kernel validates pointers and buffer lengths before ABI use.

## Disk format
Two 65-sector banks. Each starts 512-byte header (magic NXFSv002, version
2, bank index, u64 generation, payload length 32768, CRC32 payload and header,
zero padding), then 32 sorted canonical 1024-byte records.
Record: length byte, flags byte (1=directory), payload length LE u16, up to 59
path bytes at offset 4, zero padding to offset 64, payload up to 960, zero
padding. Every directory ancestor exists and is canonical. Empty records
trailing only. Both invalid banks fail closed; explicit format allowed only
when both are completely virgin. COW writes inactive data first, flush,
header last, flush and readback. A failing write unmounts service; caller
must remount to determine whether publication occurred. No destructive
fallback format. No generation wrap.
A torn write can leave one valid bank; recovery picks highest valid
generation. Physical-media durability is not claimed from simulated I/O.

## Evidence
Independent Python directory model and raw-byte parser (stdlib zlib/hashlib)
versus native Rust regular-file subprocesses. Run from this directory:

    python filesystem2_reference.py --host filesystem2-host \
        --legacy ../../nexus-r9/os/filesystem-host --out filesystem2-receipt.json

Current receipt: 1,876 cold processes, 289 random operations, 73 full direct
listings, 58 exact stat checks over three fixed seeds, 23 adverse controls,
264 I/O failures, 264 process terminations, 130 torn writes. Each cut of
atomic subtree rename or file creation recovered only old or complete new
state; R9 sectors and external sectors unchanged. The legacy R9 binary reads
its optimizer checkpoint and user file after R10 fills to 32 entries.
Both CRC-valid banks with orphan hierarchy fail closed, formatting refuses.
Host Rust and x86_64-unknown-none build succeeded. Runtime integration and
boot/VM tests owned by separate integrator; not inferred here.

R9: 7 user files + protected optimizer. R10: separate 32-record user volume
plus original unchanged R9. R10 COW mutation 65 writes + 2 flushes, not
a speed improvement against R9's 17+2. Limitations: no large files beyond
960 bytes, inode sharing, host import, access-control accounts, multiuser,
physical-media guarantee, fsck repair or general POSIX semantics.
