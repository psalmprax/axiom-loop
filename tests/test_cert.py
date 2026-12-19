"""The certificate's promise, checked by simulation and by exact numbers."""
import math
import random

from axiom_loop import audit, cert


def test_alpha_spending_sums_to_alpha():
    s = cert.AlphaSpender(0.05)
    levels = [s.next()[1] for _ in range(100_000)]
    assert levels[0] == 0.025 and abs(sum(levels) - 0.05) < 1e-6 and sum(levels) < 0.05


def test_sign_e_values_match_hand_computation():
    e = cert.SignE(wins=3, losses=1)
    by_hand = sum((2 * p) ** 3 * (2 - 2 * p) for p in cert.ALTERNATIVES) / 3
    assert abs(math.exp(e.log_e) - by_hand) < 1e-12
    assert cert.SignE().log_e == 0.0 and cert.SignE(ties=50).log_e == 0.0      # ties are no evidence
    assert cert.SignE(wins=40).log_e > math.log(1e9) and cert.SignE(losses=40).log_e < -9


def _false_certificate_rate(win_p: float, alpha: float, runs: int, pairs: int, seed: int) -> float:
    rng = random.Random(seed)
    hits = 0
    for _ in range(runs):
        e = cert.SignE()
        for _ in range(pairs):                      # peek after every single pair: the worst case
            if rng.random() < win_p:
                e.wins += 1
            else:
                e.losses += 1
            if e.log_e >= math.log(1 / alpha):
                hits += 1
                break
    return hits / runs


def test_no_improvement_is_certified_at_most_alpha_of_the_time_even_with_constant_peeking():
    assert _false_certificate_rate(0.5, 0.05, 4000, 400, 1) <= 0.05
    assert _false_certificate_rate(0.45, 0.05, 2000, 400, 2) <= 0.02
    assert _false_certificate_rate(0.5, 0.01, 4000, 400, 3) <= 0.01


def test_real_improvements_are_certified():
    assert _false_certificate_rate(0.75, 0.001, 300, 200, 4) > 0.95
    assert _false_certificate_rate(0.9, 0.0001, 300, 80, 5) > 0.95


def test_a_run_of_many_tests_keeps_its_lifetime_promise():
    """Many runs of 30 null tests each, with alpha-spending: how often does any test certify?"""
    rng = random.Random(7)
    bad_runs = 0
    for _ in range(600):
        spender, any_false = cert.AlphaSpender(0.05), False
        for _ in range(30):
            _, a = spender.next()
            e = cert.SignE()
            for _ in range(120):
                if rng.random() < 0.5:
                    e.wins += 1
                else:
                    e.losses += 1
                if e.log_e >= math.log(1 / a):
                    any_false = True
                    break
        bad_runs += any_false
    assert bad_runs / 600 <= 0.05


def _mean_false_rate(values, alpha: float, runs: int, pairs: int, seed: int) -> float:
    rng = random.Random(seed)
    hits = 0
    for _ in range(runs):
        e = cert.MeanE()
        for _ in range(pairs):                      # peek after every single pair
            e.add([0.0], [rng.choice(values)], 1.0)  # saving d = base - cand
            if e.log_e >= math.log(1 / alpha):
                hits += 1
                break
    return hits / runs


def test_mean_cost_test_keeps_its_promise_under_constant_peeking():
    no_gain = [-0.9, -0.1, 0.0, 0.0, 0.1, 0.9]                       # big swings, zero mean
    assert _mean_false_rate(no_gain, 0.05, 3000, 300, 11) <= 0.05
    assert _mean_false_rate([-1.0, 1.0], 0.05, 3000, 300, 12) <= 0.05
    assert _mean_false_rate([-0.9, -0.2, 0.0, 0.1, 0.9], 0.05, 2000, 300, 13) <= 0.02   # slightly worse on average
    # many fast-but-tiny wins do not outweigh rare big losses: this is what the sign test got wrong
    assert _mean_false_rate([0.05] * 9 + [-1.0], 0.05, 1000, 300, 14) <= 0.01
    assert _mean_false_rate([-0.1, 0.0, 0.2, 0.9], 0.001, 300, 200, 15) > 0.95          # a real saving is certified


def test_mean_e_matches_hand_computation():
    e = cert.MeanE()
    e.add([2.0, 9.0], [6.0, 5.0], 10.0)                                # savings +0.4 and -0.4
    by_hand = sum((1 + lam * 0.4) * (1 - lam * 0.4) for lam in cert.LAMBDAS) / 3
    assert abs(math.exp(e.log_e) - by_hand) < 1e-12 and abs(e.log_e - e.log_e_worse) < 1e-12
    assert (e.n, e.wins, e.losses, e.ties) == (2, 1, 1, 0) and abs(e.saved) < 1e-12
    big = cert.MeanE()
    big.add([0.0], [100.0], 10.0)                                      # savings are capped at one task budget
    assert abs(math.exp(big.log_e) - sum(1 + lam for lam in cert.LAMBDAS) / 3) < 1e-12


def test_test_object_vetoes_stops_and_records():
    t = cert.Test("A", "cand", "base", k=1, alpha=0.025)
    t.add("nnps", [1] * 12, [9] * 12, 10)
    assert t.decide() == "certified" and t.record()["wins"] == 12 and abs(t.record()["saved"] - 9.6) < 1e-9
    v = cert.Test("A", "cand", "base", k=1, alpha=0.025)
    v.add("nnps", [1] * 40, [9] * 40, 10)
    v.add("mag", [9] * 12, [1] * 12, 10)             # one project clearly worse
    assert v.decide() == "vetoed"
    f = cert.Test("A", "cand", "base", k=1, alpha=0.025)
    f.add("nnps", [1, 9] * 40, [9, 1] * 40, 10)
    assert f.decide() == "futile"
    x = cert.Test("A", "cand", "base", k=1, alpha=0.025)
    x.add("nnps", [1] * 3, [9] * 3, 10)
    assert x.decide() == "open" and x.decide(last=True) == "exhausted"


def test_judge_quarantine_needs_confidence():
    lo, hi = audit.clopper_pearson(0, 20)
    assert lo == 0.0 and abs(hi - (1 - 0.025 ** (1 / 20))) < 1e-9
    assert not audit.quarantined(1, 20) and not audit.quarantined(2, 5)    # too little evidence to condemn
    assert audit.quarantined(6, 6) and audit.quarantined(30, 100)
