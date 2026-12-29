"""Exact branch-level model of reciprocal retirement in a public DQI endnode.

This is a proposed source scheduling transformation, not a modified KMB.
All widths are clean helper counts relative to the retained input words.
"""
from dataclasses import dataclass


def mul(a: int, b: int, degree: int = 12, modulus: int = 0x1053) -> int:
    out = 0
    while b:
        if b & 1:
            out ^= a
        b >>= 1
        a <<= 1
        if a >> degree:
            a ^= modulus
    return out


def inv(a: int, degree: int = 12, modulus: int = 0x1053) -> int:
    if not a:
        return 0
    result, p = 1, (1 << degree) - 2
    while p:
        if p & 1:
            result = mul(result, a, degree, modulus)
        a = mul(a, a, degree, modulus)
        p >>= 1
    return result


def dot(a: int, b: int) -> int:
    return (a & b).bit_count() & 1


def baseline(t, words, scale_masks, retire_mask, degree=12, modulus=0x1053):
    if not t or len(words) != len(scale_masks):
        raise ValueError('nonzero multiplier and one mask per word required')
    u = inv(t, degree, modulus)
    values = tuple(mul(w, t, degree, modulus) for w in words)
    # X-basis measurement of old words and U creates phases, corrected separately.
    phase = dot(retire_mask, u) ^ dot(retire_mask, inv(t, degree, modulus))
    for w, v, m in zip(words, values, scale_masks):
        phase ^= dot(m, w) ^ dot(m, mul(v, u, degree, modulus))
    return t, values, phase


def retired(t, words, scale_masks, retire_mask, second_mask, degree=12, modulus=0x1053):
    if not t or len(words) != len(scale_masks):
        raise ValueError('nonzero multiplier and one mask per word required')
    u = inv(t, degree, modulus)
    # Retire U and settle its phase before scaling disjoint words.
    phase = dot(retire_mask, u) ^ dot(retire_mask, inv(t, degree, modulus))
    values = tuple(mul(w, t, degree, modulus) for w in words)
    for w, m in zip(words, scale_masks):
        phase ^= dot(m, w)
    # Regenerate U only after all product temporaries are freed.
    u2 = inv(t, degree, modulus)
    for v, m in zip(values, scale_masks):
        phase ^= dot(m, mul(v, u2, degree, modulus))
    # Extra random HMR branch has no residual phase.
    phase ^= dot(second_mask, u2) ^ dot(second_mask, inv(t, degree, modulus))
    return t, values, phase


@dataclass(frozen=True)
class ResourceStep:
    label: str
    persistent: int
    transient: int

    @property
    def peak(self):
        return self.persistent + self.transient


def resource_ledger():
    """Derived from compact_inverse22, phase_inverse12, and endnode source contracts.

    At entry U is one of the retained words. After ci22 and swap, T occupies
    that same retained physical register; U is a 12-bit temporary. No quantum
    helpers are needed by xor_product or phase_product (parity pivots restored).
    """
    old = (ResourceStep('initial reciprocal',0,22),
           ResourceStep('four sequential scales and repairs',12,12),
           ResourceStep('retire U then repay inverse phase',0,12))
    new = (ResourceStep('initial reciprocal',0,22),
           ResourceStep('early retire U and repay',0,12),
           ResourceStep('four scales, retain classical masks',0,12),
           ResourceStep('regenerate reciprocal',0,22),
           ResourceStep('repay four masks',12,0),
           ResourceStep('retire second reciprocal and repay',0,12))
    return old, new


def audit():
    # Bilinearity in each data word and phase mask extends these checks to all
    # 4096^4 inputs and 2^72 phase masks for every allowed multiplier.
    checks = 0
    for t in range(1, 4096):
        u = inv(t)
        assert mul(t,u) == 1
        assert inv(u) == t
        for i in range(12):
            v = mul(1 << i, t)
            restored = mul(v, u)
            assert restored == 1 << i
            for j in range(12):
                assert dot(1 << j, restored) == int(i == j)
                checks += 1
    old, new = resource_ledger()
    return {'nonzero_multipliers':4095,'basis_value_mask_checks':checks,
            'baseline_peak_helpers':max(s.peak for s in old),
            'candidate_peak_helpers':max(s.peak for s in new),
            'static_T_like_extra':65+27,'extra_HMR_word_bits':12,
            'extra_peak_classical_scale_mask_bits':36,
            'full_decoder_verified':False}


def emit_retired_scale_block(builder, reciprocal, multiplier, words, *,
                             hmr_word, phase_inverse, deferred_scale, repay,
                             compact_inverse):
    """Drop-in *proposed* F4 replacement after the original reciprocal swap.

    Callers must certify nonzero multiplier, disjoint words, and no use of the
    old reciprocal or measurement masks beyond this block. Primitive helpers
    follow their existing source contracts. No external package imports here.
    """
    words = tuple(words)
    registers = [tuple(reciprocal), tuple(multiplier), *map(tuple, words)]
    flat = [wire for reg in registers for wire in reg]
    if any(len(reg) != 12 for reg in registers) or len(set(flat)) != len(flat):
        raise ValueError('expected disjoint 12-bit registers')
    mask = hmr_word(builder, reciprocal)
    phase_inverse(builder, multiplier, mask)
    builder.free(mask)
    masks = [deferred_scale(builder, word, multiplier) for word in words]
    recovered = compact_inverse(builder, multiplier)
    for word, mask in zip(words, masks):
        repay(builder, word, recovered, mask)
    mask = hmr_word(builder, recovered)
    phase_inverse(builder, multiplier, mask)
    builder.free(mask)
