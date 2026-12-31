"""Stdlib-only end-to-end test of the public unit runner."""
import itertools
import unittest
from axiom_loop.nexus.contract import (
    ContractError, canonical_bytes, content_id, parse_json, run_case, rational, finite_field,
)


class ContractTests(unittest.TestCase):
    def test_all_track_a_units(self):
        for i in range(1, 17):
            with self.subTest(unit=i):
                receipt = run_case(i, {})
                self.assertEqual(receipt["unit_id"], i)
                self.assertTrue(receipt["passed"], receipt)
                self.assertEqual(set(receipt), {"unit_id", "passed", "observed", "expected", "scope", "sources"})
                self.assertEqual(len(content_id(receipt)), 64)

    def test_canonical_rejects_noncanonical_and_cycles(self):
        self.assertEqual(parse_json(b'{"a":1}'), {"a": 1})
        for wire in (b'{ "a":1}', b'{"a":-0}', b'{"a":1e0}', b'{"a":null,"a":null}'):
            with self.subTest(wire=wire), self.assertRaises(ContractError):
                parse_json(wire)
        cyc = []
        cyc.append(cyc)
        with self.assertRaises(ContractError):
            canonical_bytes(cyc)

    def test_field_irreducibility_independent_small_factor_oracle(self):
        def remainder(poly, divisor, prime):
            row = list(poly)
            for k in range(len(row) - 1, len(divisor) - 2, -1):
                scale = row[k]
                shift = k - len(divisor) + 1
                for j, coefficient in enumerate(divisor):
                    row[shift + j] = (row[shift + j] - scale * coefficient) % prime
            return row[:len(divisor) - 1]

        cases = 0
        for prime in (2, 3, 5):
            for degree in (2, 3, 4):
                divisors = [
                    [*coeff, 1]
                    for d in range(1, degree // 2 + 1)
                    for coeff in itertools.product(range(prime), repeat=d)
                ]
                for coeff in itertools.product(range(prime), repeat=degree):
                    poly = [*coeff, 1]
                    expected = not any(not any(remainder(poly, factor, prime)) for factor in divisors)
                    try:
                        finite_field(prime, poly, [0] * degree)
                        accepted = True
                    except ContractError:
                        accepted = False
                    self.assertEqual(accepted, expected, (prime, poly))
                    cases += 1
        self.assertEqual(cases, 920)

    def test_actual_gf4096_polynomial_exact_representation(self):
        modulus = [(0x1053 >> i) & 1 for i in range(13)]
        f = finite_field(2, modulus, [0, 1] + [0] * 10)
        self.assertEqual(f["modulus"], modulus)
        self.assertEqual(parse_json(canonical_bytes(f)), f)

    def test_explicit_rational_normalization(self):
        self.assertEqual(rational(0, -55), rational(0))
        self.assertEqual(rational(-2, -4), rational(1, 2))
        with self.assertRaises(ContractError):
            rational(True, 1)


if __name__ == "__main__":
    unittest.main()
