"""One token space shared by all three projects.

Prompts are printable ASCII, one token per character. Answers use dedicated
tokens per domain so a domain's grammar can be enforced by masking.
"""
from __future__ import annotations

SPECIALS = ["<pad>", "<bos>", "<eos>", "<sep>", "<nnps>", "<mag>", "<apedp>"]
CHARS = [chr(c) for c in range(32, 127)]

NNPS_OPS = ["rev", "sort", "add1", "sub1", "mul2", "mul3", "div2", "neg", "sq", "abs", "evens", "odds",
            "pos", "negs", "take2", "take3", "drop1", "drop2", "cumsum", "cummax", "dedup", "diff", "init", "rotl"]
MAG_OPS = ["m+", "m*", "m/", "m1", "mr", "ms"]
APEDP_OPS = ["a+", "a-", "a*", "a/", "aexp", "alog", "asin", "acos", "asqrt", "asq", "aneg", "aa", "ab", "ac"]

TOKENS = SPECIALS + CHARS + [f"n:{o}" for o in NNPS_OPS] + MAG_OPS + APEDP_OPS
ID = {t: i for i, t in enumerate(TOKENS)}
VOCAB = 160
assert len(TOKENS) <= VOCAB

PAD, BOS, EOS, SEP = (ID[t] for t in SPECIALS[:4])
DOMAIN = {"nnps": ID["<nnps>"], "mag": ID["<mag>"], "apedp": ID["<apedp>"]}
NNPS_IDS = [ID[f"n:{o}"] for o in NNPS_OPS]
MAG_IDS = [ID[o] for o in MAG_OPS]
APEDP_IDS = [ID[o] for o in APEDP_OPS]


def prompt_ids(domain: str, text: str) -> list[int]:
    bad = [c for c in text if c not in ID or len(c) != 1]
    if bad:
        raise ValueError(f"prompt has characters outside printable ASCII: {bad[:5]}")
    return [BOS, DOMAIN[domain], *(ID[c] for c in text), SEP]


def sequence(domain: str, text: str, answer: list[int]) -> list[int]:
    return [*prompt_ids(domain, text), *answer, EOS]
