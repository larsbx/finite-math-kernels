"""Specification of the toy, written before the implementation.

Run:  python3 -m unittest -v
"""
import unittest
from math import isqrt

from stepanov import (
    add, evaluate, hasse, mul, power, shift,
    char_sum, level_set, a_p, a_p2_by_counting, frobenius_angle,
    choose_params, stepanov,
)

F = (1, 1, 0, 1)  # f(x) = x^3 + x + 1, disc = -31: squarefree for p != 2, 31


class Polynomials(unittest.TestCase):
    p = 13

    def test_hasse_kills_frobenius_powers(self):
        # D^k x^{pj} = binom(pj, k) x^{pj-k} = 0 for 0 < k < p   (Lucas)
        xp2 = shift((1,), 2 * self.p)
        for k in range(1, self.p):
            self.assertEqual(hasse(xp2, k, self.p), ())

    def test_hasse_leibniz(self):
        u, v, p = (1, 2, 3, 4), (5, 0, 6), self.p
        for k in range(6):
            rhs = ()
            for i in range(k + 1):
                rhs = add(rhs, mul(hasse(u, i, p), hasse(v, k - i, p), p), p)
            self.assertEqual(hasse(mul(u, v, p), k, p), rhs)

    def test_power_matches_repeated_mul(self):
        p = self.p
        self.assertEqual(power(F, 5, p), mul(mul(mul(mul(F, F, p), F, p), F, p), F, p))


class Weil(unittest.TestCase):
    """RH for an elliptic curve: Frobenius eigenvalues lie on |alpha| = sqrt(p)."""

    primes = (5, 7, 11, 13, 17, 19, 23)

    def test_hasse_bound(self):
        for p in self.primes:
            self.assertLessEqual(a_p(F, p) ** 2, 4 * p)

    def test_eigenvalues_on_circle_by_counting_over_Fp2(self):
        # a_{p^2} = alpha^2 + conj(alpha)^2 = a_p^2 - 2 alpha conj(alpha);
        # counting over F_{p^2} confirms alpha * conj(alpha) = p, i.e. |alpha| = sqrt(p).
        for p in self.primes:
            self.assertEqual(a_p2_by_counting(F, p), a_p(F, p) ** 2 - 2 * p)

    def test_level_sets_partition(self):
        for p in self.primes:
            roots = sum(evaluate(F, x, p) == 0 for x in range(p))
            plus, minus = level_set(F, p, 1), level_set(F, p, -1)
            self.assertEqual(len(plus) + len(minus) + roots, p)
            self.assertEqual(len(plus) - len(minus), char_sum(F, p))

    def test_angle_in_range(self):
        from math import pi
        for p in self.primes:
            self.assertTrue(0 <= frobenius_angle(F, p) <= pi)


class Stepanov(unittest.TestCase):
    """The auxiliary polynomial: nonzero, vanishing to order M on S, degree-bounded."""

    def check(self, p, eps):
        cert = stepanov(F, p, eps)
        S = level_set(F, p, eps)
        self.assertNotEqual(cert.R, ())
        self.assertEqual(cert.size_S, len(S))
        for a in S:
            for k in range(cert.params.M):
                self.assertEqual(evaluate(hasse(cert.R, k, p), a, p), 0)
        self.assertLessEqual(len(S) * cert.params.M, cert.deg_R)  # multiplicity count
        self.assertLessEqual(len(S), cert.bound)
        self.assertLess(cert.bound, p)  # nontrivial
        return cert

    def test_p53(self):
        for eps in (1, -1):
            self.check(53, eps)

    def test_p101(self):
        self.check(101, 1)

    def test_params_feasible(self):
        for p in (53, 101, 211):
            P = choose_params(p, 3)
            self.assertGreater(P.unknowns, P.conditions)
            self.assertLess(P.M, p)


if __name__ == "__main__":
    unittest.main()
