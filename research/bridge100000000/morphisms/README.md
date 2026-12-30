# Rank-two finite versus infinite continuation; 16M-case campaign
IDs 16000000–31999999. See PROOF.md for all-order splitting theorem, no finite-depth cutoff corollary, exact injective domain and arithmetic bounds. No production changes.
Run from this directory (standard C++17 and system OpenSSL libcrypto):
```sh
sha256sum -c SHA256SUMS     # check original receipt first
g++ -O3 -std=c++17 -Wno-deprecated-declarations campaign.cpp -lcrypto -o campaign
./campaign .
g++ -O3 -std=c++17 -Wno-deprecated-declarations replay.cpp -lcrypto -o replay
./replay .
python verify_ledger.py
```
For signed-overflow/undefined-behavior checks, compile replay with `-fsanitize=undefined -fno-sanitize-recover=all` and rerun. No giant raw data file; deterministic inputs and cryptographic block digests are the reproducible full evidence. Blocks.jsonl hashes and compact witnesses are deterministic. Runtime/logs can vary. Root summary includes 16M actual evaluated cases, independent per-coefficient comparisons, and separate whole-ledger replay. Extra replay does not add to campaign counts.
