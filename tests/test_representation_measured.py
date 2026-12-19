"""The law tools on published measurements: orbits in three systems and electron speeds."""
import sympy as sp

from axiom_loop.representation import correspondence, measured


def test_the_data_file_names_its_sources():
    data = measured.load()
    systems = data["orbits"]["systems"]
    assert set(systems) == {"Sun", "Jupiter", "Saturn"}
    assert all(s["page"].startswith("https://nssdc.gsfc.nasa.gov/") and len(s["bodies"]) >= 4 for s in systems.values())
    assert all(len(row) == 3 and row[1] > 0 and row[2] > 0 for s in systems.values() for row in s["bodies"])
    electrons = data["electrons"]
    assert "10.1119/1.1970770" in electrons["source"] and electrons["page"].startswith("https://")
    assert len(electrons["kinetic_energy_mev"]) == len(electrons["speed_squared_over_c_squared"]) == 5


def test_a_law_fitted_on_four_planets_predicts_bodies_it_never_saw():
    result = measured.orbits()
    assert result["fitted_on"] == ["Mercury", "Venus", "Earth", "Mars"]
    assert abs(result["fitted_exponent"] - 1.5) < 2e-3 and result["nearest_simple_exponent"] == "3/2"
    assert set(result["predicted"]) == {"Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"}
    assert result["largest_error_on_unseen_bodies"] < 0.02
    rivals = result["largest_error_of_rival_exponents"]
    assert rivals["3/2"] == result["largest_error_on_unseen_bodies"] and rivals["1"] > 0.5 and rivals["2"] > 2
    # The exponent carries to two other systems; one moon of each sets the constant.
    jupiter, saturn = result["other_systems"]["Jupiter"], result["other_systems"]["Saturn"]
    assert jupiter["constant_from"] == "Io" and len(jupiter["predicted"]) == 3 and jupiter["largest_error"] < 1e-3
    assert saturn["constant_from"] == "Mimas" and len(saturn["predicted"]) == 7 and saturn["largest_error"] < 0.03
    assert sum(abs(e) < 2e-3 for e in saturn["predicted"].values()) == 6        # all but one printed value
    assert all(abs(s["own_fitted_exponent"] - 1.5) < 5e-3 for s in (jupiter, saturn))
    # The same exponent follows from the equations of motion alone.
    assert result["exponent_from_the_scaling_symmetry"] == "3/2" and result["symmetry_verdict"] == "proved"
    assert abs(result["measured_minus_symmetry"]) < 2e-3
    fewer = measured.orbits(train=3)
    assert fewer["fitted_on"] == ["Mercury", "Venus", "Earth"] and len(fewer["predicted"]) == 6
    assert fewer["largest_error_on_unseen_bodies"] < 0.02


def test_measured_electron_speeds_reject_the_classical_law_and_fit_the_relativistic_one():
    result = measured.electrons()
    classical, relativistic = result["laws"]["classical"], result["laws"]["relativistic"]
    assert classical["faster_than_light"] == 5 and classical["largest_deviation_in_sigma"] > 100
    assert relativistic["faster_than_light"] == 0 and relativistic["largest_deviation_in_sigma"] < 1
    assert relativistic["chi_square"] < result["runs"] < classical["chi_square"]
    relation = result["relation"]
    assert relation["number"] == 3 and relation["relation"] == "equal in a limit"       # they agree for slow electrons
    assert relation["told_apart_by_these_measurements"] and relation["separation_in_sigma"] > 100
    assert relation["most_telling_run_mev"] == 15.0


def test_a_decimal_constant_does_not_hide_a_limit():
    x = sp.Symbol("x", positive=True)
    found = correspondence.relation(2 * x / 0.511, 1 - (1 + x / 0.511) ** -2, x, small=x)
    assert found["number"] == 3 and found["verdict"].status == "measured" and found["verdict"].error < 1e-9
    exact = correspondence.relation(2 * x, 1 - (1 + x) ** -2, x, small=x)
    assert exact["number"] == 3 and exact["verdict"].status == "proved"
    assert correspondence.relation(3 * x, 1 - (1 + x) ** -2, x, small=x)["number"] is None      # the limit is 3/2
