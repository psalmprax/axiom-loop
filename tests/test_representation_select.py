"""Trying representations in a learned order, and carrying that order to other fields (W01, W09, W17)."""
import numpy as np
import pytest

from axiom_loop.representation import select


def test_each_transformation_applies_only_where_it_should_and_is_checked():
    rng = np.random.default_rng(0)
    expected = {"evolve": "collective coordinates", "power": "complex amplitudes",
                "apply": "structured matrix", "solve": "linearizing variable"}
    for kind, fields in select.FIELDS.items():
        for domain in fields:
            problem = select.make(domain, kind, rng)
            gains = {name: fn(problem).gain for name, fn in select.TRANSFORMS.items()}
            assert [name for name, g in gains.items() if g > 0] == [expected[kind]], (kind, domain)
            attempt = select.TRANSFORMS[expected[kind]](problem)
            assert attempt.verdict.ok and attempt.cost_after < attempt.cost_before
    generic = select.Problem("learning", "apply", dict(matrix=rng.standard_normal((30, 30))))
    assert select.structured(generic).gain == 0                      # no structure: stay dense
    hard = select.Problem("ecology", "solve", dict(rate="sin(x)", steps=500))
    assert not select.linearizing(hard).verdict.ok and select.linearizing(hard).gain == 0


def test_rate_laws_are_parsed_not_run():
    marker = []
    assert str(select.rate_law("3*x*(1 - x/7)")[0]) in ("3*x*(1 - x/7)", "3*x*(-x/7 + 1)")
    for text in ("marker.append(1)", "__import__('os').getcwd()", "x.__class__", "(lambda: 1)()", "y + 1"):
        with pytest.raises(ValueError):
            select.rate_law(text)
        with pytest.raises(ValueError):
            select.linearizing(select.Problem("ecology", "solve", dict(rate=text, steps=10)))
    assert marker == []


def test_the_weighted_objective_picks_among_verified_descriptions():
    rng = np.random.default_rng(0)
    long = select.make("mechanics", "evolve", rng)
    kept = select.choose(long)
    assert kept.transformation == "collective coordinates" and kept.cost_after < kept.cost_before / 10
    assert select.choose(long, weights=(1, 0, 0, 1)).transformation == "collective coordinates"
    once = select.Problem("mechanics", "evolve", dict(long.data, steps=1))
    assert select.choose(once).transformation == "collective coordinates"
    assert select.choose(once, weights=(1, 0, 0, 1)).transformation == "as posed"      # not worth setting up for one step
    # A circulant matrix of rank two: fewest multiplications as two factors, least memory as one row.
    i = np.arange(64)
    wave = np.cos(2 * np.pi * 3 * i / 64)
    both = select.Problem("signal", "apply", dict(matrix=wave[(i[:, None] - i[None, :]) % 64]))
    forms = {a.detail.get("form"): a for a in select.descriptions(both)}
    assert {"low rank", "circulant"} <= set(forms) and "dense" not in forms
    assert forms["low rank"].cost_after < forms["circulant"].cost_after
    assert forms["circulant"].memory < forms["low rank"].memory
    assert select.choose(both, weights=(1, 0, 0, 0)).detail["form"] == "low rank"
    assert select.choose(both, weights=(0, 1, 0, 0)).detail["form"] == "circulant"
    # An approximation is admissible only within the error bound, and a weight on error can still rule it out.
    noisy = rng.standard_normal((120, 6)) @ rng.standard_normal((6, 90)) + 1e-3 * rng.standard_normal((120, 90))
    approximate = select.Problem("learning", "apply", dict(matrix=noisy, tolerance=0.01))
    assert select.choose(approximate, epsilon=1e-6).transformation == "as posed"
    loose = select.choose(approximate, epsilon=0.01)
    assert loose.detail["form"] == "low rank" and 0 < loose.verdict.error <= 0.01
    assert select.choose(approximate, weights=(1, 0, 1e9, 0), epsilon=0.01).transformation == "as posed"
    plain = select.Problem("learning", "apply", dict(matrix=rng.standard_normal((30, 30))))
    assert [a.transformation for a in select.descriptions(plain)] == ["as posed"]


def test_every_description_can_be_run_and_gives_the_answer_as_posed():
    rng = np.random.default_rng(3)
    for kind, fields in select.FIELDS.items():
        for domain in fields:
            problem = select.make(domain, kind, rng)
            for attempt in select.descriptions(problem)[1:]:
                before, after, agree = select.measure(attempt, repeats=1)
                assert agree and before > 0 and after > 0, (kind, domain, attempt.detail)
                assert attempt.seconds == (before, after, agree)
    with pytest.raises(ValueError):
        select.measure(select.descriptions(problem)[0])                    # the problem as posed has nothing to compare


def test_the_stopwatch_can_overrule_the_operation_count():
    rng = np.random.default_rng(4)
    long = select.make("mechanics", "evolve", rng)
    timed = select.choose(long, by="time", repeats=2)
    assert timed.transformation == "collective coordinates"
    assert timed.seconds[2] and timed.seconds[1] < timed.seconds[0] / 5      # cosines against a stepped integration
    # A circulant matrix of size 64: fewer multiplications through the transform, yet slower than the plain product.
    values, i = rng.standard_normal(64), np.arange(64)
    small = select.Problem("signal", "apply", dict(matrix=values[(i[:, None] - i[None, :]) % 64]))
    counted, timed = select.choose(small), select.choose(small, by="time", repeats=5)
    assert counted.detail["form"] == "circulant"
    assert timed.transformation == "as posed" and timed.seconds == (timed.seconds[0], timed.seconds[0], True)
    assert select.measured_gain(counted) == 0                               # verified and the same answer, but not faster
    with pytest.raises(ValueError):
        select.choose(small, by="guess")
    plain = select.Problem("learning", "apply", dict(matrix=rng.standard_normal((30, 30))))
    assert select.choose(plain, by="time").transformation == "as posed"
    report = select.counts_against_time(seed=1, n=8, repeats=1)
    assert sum(row["problems"] for row in report.values()) == 8
    assert all(row["same_choice"] <= row["problems"] and row["slowest"] <= row["median"] <= row["fastest"]
               for row in report.values())


def test_shape_ignores_the_field_of_origin():
    rng = np.random.default_rng(1)
    shapes = {kind: {select.shape(select.make(d, kind, rng)) for d in fields} for kind, fields in select.FIELDS.items()}
    assert all(len(v) == 1 for v in shapes.values()) and len(set().union(*shapes.values())) == 4


def test_a_learned_order_beats_guessing_at_equal_attempts():
    result = select.adaptive_experiment(seed=0, n=200, budget=1)
    assert result["learned"] >= 180 and result["learned_last_half"] == 100
    assert result["random"] < 80 and result["fixed"] < 80
    assert result["p_learned_better_than_random"] < 1e-6
    with pytest.raises(ValueError):
        select.Selector("colour")


def test_what_is_learned_in_one_field_carries_to_two_others():
    result = select.transfer_experiment(seed=0)
    for name, row in result.items():
        assert row["by_shape"] == row["of"], name                    # right at the first attempt, in every field
    for name in ("evolve/circuits", "evolve/optics", "power/circuits", "power/optics"):
        assert result[name]["by_domain"] <= 10 and result[name]["untaught"] <= 10
    assert result["evolve/mechanics"]["by_domain"] == 20 and result["power/mechanics"]["by_domain"] == 20
