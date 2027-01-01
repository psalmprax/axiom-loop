# NEXUS-QOS R9: additive native user file service

This native Rust extension preserves the existing **NXFSv001** disk format byte-for-byte, the dual-bank COW journal at LBAs 3–36, and every original internal ABI symbol. It operates on the same mounted snapshot and internal lock: no second filesystem, reformat, migration, directory namespace, or external sharing. Ordinary user creation is bounded to seven files, each 0–960 binary bytes, with the reserved eighth optimizer checkpoint `/.nexus-opt`. A historical eight-user-record volume can still be read/exported without truncation.

## Trusted-kernel ABI

The kernel must validate pointer ranges and non-overlap; these are trusted kernel-buffer APIs, not unvalidated ring-3 user pointers. `filesystem.h` declares:

- `nxfs_user_create_data(path,path_len,data,data_len)`: atomically create an absent path with complete bytes. Empty data allows NULL only with length zero. No overwrite.
- `nxfs_user_copy(src,src_len,dst,dst_len)`: atomically copy existing bytes to absent target, no intermediate empty file. Both names validated under the existing flat grammar. No overwrite or reserved access.
- `nxfs_user_copy_if(src,src_len,dst,dst_len,generation,expected_sha,sha_len)`: same atomic copy conditioned on positive whole-volume generation and source SHA-256 exactly 32 bytes. A stale snapshot returns -12, even if an unrelated file changed; it writes nothing.
- `nxfs_user_stat(path,path_len,out,cap)`: requires cap ≥56; returns exactly 56 little-endian bytes: version:u32=1, size:u32, volume generation:u64, CRC32:u32, flags:u32=0, content SHA-256[32]. Read-only; no file changes.
- `nxfs_user_export(out,cap)`: returns canonical user snapshot bytes, maximum 8320, requiring a trusted sufficiently large kernel buffer. Excludes exact reserved checkpoint name. Full capacity checked before any output; no partial buffer output on error. Read-only and never called implicitly. An explicit guest export command may transport the bytes through its local interface; the ABI itself sends nothing externally.

New error codes -12 stale guard and -13 reserved user-policy refusal. Original negative codes and no-output-on-error preserved. User creation cap is checked under the filesystem lock rather than a stale UI count. Existing raw internal ABI remains available to trusted kernel callers, including checkpoint maintenance; these additive user helpers enforce only that bounded namespace policy, not general ownership/ACLs.

### User export binary format

All integer fields little-endian. Header (64 bytes): magic ASCII NXUSER01 (8), version:u32=1, user record count:u32, snapshot generation:u64, payload byte length:u32, flags:u32=0, payload SHA-256[32]. Then exactly count records sorted lexicographically by absolute path bytes. Each record: path length:u16 (2–32), data length:u16 (0–960), data CRC32:u32, data SHA-256[32], path bytes including leading slash (no NUL), data bytes. No padding or trailing data. Digest in header covers exactly bytes after header. SHA-256 gives content identity and independent byte checking, not access control, signature, or protection against a maliciously rewritten entire export. The on-disk CRC semantics are unchanged.

## Recovery and comparison

Native atomic copy writes one existing inactive bank: 17 sectors and two flushes, then read-back validation. The actual old `read → create → write` baseline writes 34 sectors and four flushes for a nonempty file; independent cold replay demonstrates an intermediate empty destination in that old two-operation sequence. New atomic create and copy recover only complete old or complete new snapshots on all tested cuts. This is I/O and atomicity evidence, not a generalized wall-time or storage capacity advantage.

## Reproduce

Isolated files here are from original source SHA d607e2287eca348118737e0ec91122d3c9ee5401517f8d21860b688ab5fb0cbc (LOOP base efcfeff7499297a069e071aaeedcd93a436ebea2). Final source SHA eba9abdadd4a52c81a43f3002af6bfd233a087cedd6230b1603c1bc307377cb7.

Build the host adapter with Rust 1.85.1+ and C compiler:

```bash
rustc --edition=2021 --crate-type staticlib -C opt-level=3 -C overflow-checks=yes filesystem.rs -o filesystem-host.a
gcc -O2 -Wall -Wextra -Werror -Wno-misleading-indentation filesystem_host_r9.c filesystem-host.a -lpthread -ldl -lm -o filesystem-host
python filesystem_reference_r9.py --host ./filesystem-host --legacy /path/to/old-v1-host --source ./filesystem.rs --output ./filesystem-r9-receipt.json
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=s -C panic=abort -C code-model=small -C relocation-model=pic -C no-redzone=yes -C overflow-checks=yes filesystem.rs -o filesystem-guest.a
```

Actual native evidence: 1904 separate cold host processes; 720 randomized CRUD/guard/copy/stat/export operations across three independent seeds; 178 exact export matches and 124 SHA boundary/stat/export roundtrips plus 36 randomized stats; 29 adverse/policy/legacy controls; 140 I/O-failure cuts, 72 actual process-exit cuts, 34 torn writes across both operations; five single-bank corruption fallbacks and dual-bank refusal; old v1 binary read new files exactly; all protected surrounding sectors unchanged. Existing unit tests 2/2 (512 CRC comparisons). Parent has a separate independent audit of binary stat and guarded copy/export.

Limitations: unchanged eight-record disk capacity and flat path grammar, no general directories/VFS/ACL or secure deletion, no authentication of disk against adversarial checksum recomputation, no physical power-loss qualification. Guest static library compiled; full guest command/UI integration and boot testing belong to the LOOP integration worker.
