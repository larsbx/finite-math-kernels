"""Specification of the toy, written before the implementation.

Run:  python3 -m unittest -v
"""
import unittest

import numpy as np

from stepanov import (
    add, evaluate, hasse, mul, power, shift,
    GF, a_q, char_sum, level_set, a_p, frobenius_angle,
    choose_params, stepanov,
    a_q_bound, frobenius_traces, real_root_candidates, amplify,
)

F = (1, 1, 0, 1)  # f(x) = x^3 + x + 1, disc = -31: squarefree for p != 2, 31


class Polynomials(unittest.TestCase):
    p = 13

    def test_hasse_kills_frobenius_powers(self):
        # D^k x^{qj} = binom(qj, k) x^{qj-k} = 0 for 0 < k < q = p^n   (Lucas)
        for q in (self.p, self.p ** 2):
            xq2 = shift((1,), 2 * q)
            for k in range(1, q):
                self.assertEqual(hasse(xq2, k, self.p), ())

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


class FiniteField(unittest.TestCase):
    fields = ((3, 1), (3, 2), (3, 3), (5, 2), (7, 2), (2, 4))

    def test_multiplicative_group_and_inverses(self):
        for p, n in self.fields:
            K, xs = GF(p, n), np.arange(1, p ** n)
            inv = K.exp[(-K.log[xs]) % (K.q - 1)]
            self.assertTrue(np.all(K.mul(xs, inv) == 1))

    def test_distributive(self):
        rng = np.random.default_rng(0)
        for p, n in self.fields:
            K = GF(p, n)
            a, b, c = rng.integers(0, K.q, (3, 200))
            self.assertTrue(np.all(K.mul(a, K.add(b, c)) == K.add(K.mul(a, b), K.mul(a, c))))

    def test_frobenius_fixes_exactly_the_prime_field(self):
        for p, n in self.fields:
            K, xs = GF(p, n), np.arange(p ** n)
            frob = K.pow(xs, p)
            self.assertTrue(np.all(K.pow(xs, K.q) == xs))
            self.assertEqual(int(np.sum(frob == xs)), p)

    def test_constants_embed(self):
        # an integer c < p is the element c, so F_p-polynomials evaluate directly
        K = GF(5, 2)
        self.assertEqual(int(K.add(np.array([3]), np.array([4]))[0]), 2)
        self.assertEqual(int(K.mul(np.array([3]), np.array([4]))[0]), 2)


class Weil(unittest.TestCase):
    """RH for an elliptic curve: Frobenius eigenvalues lie on |alpha| = sqrt(p)."""

    primes = (5, 7, 11, 13, 17, 19, 23)

    def test_hasse_bound(self):
        for p in self.primes:
            self.assertLessEqual(a_p(F, p) ** 2, 4 * p)

    def test_traces_over_extensions_follow_the_zeta_recurrence(self):
        # a_{p^n} = alpha^n + beta^n with alpha + beta = a_p, alpha beta = p:
        # counting over F_{p^n} matches s_n = a s_{n-1} - p s_{n-2}.
        for p, top in ((3, 5), (5, 4), (7, 3), (11, 2), (13, 2)):
            s = frobenius_traces(a_p(F, p), p, top)
            for n in range(1, top + 1):
                self.assertEqual(a_q(F, p, n), s[n])

    def test_level_sets_partition(self):
        for p, n in ((5, 1), (7, 1), (3, 3), (5, 2)):
            q = p ** n
            K = GF(p, n)
            roots = int(np.sum(K.evaluate(F, np.arange(q)) == 0))
            plus, minus = level_set(F, p, 1, n), level_set(F, p, -1, n)
            self.assertEqual(len(plus) + len(minus) + roots, q)
            self.assertEqual(len(plus) - len(minus), char_sum(F, p, n))

    def test_angle_in_range(self):
        from math import pi
        for p in self.primes:
            self.assertTrue(0 <= frobenius_angle(F, p) <= pi)


class Stepanov(unittest.TestCase):
    """The auxiliary polynomial: nonzero, vanishing to order M on S, degree-bounded."""

    def check(self, p, eps, n=1):
        cert = stepanov(F, p, eps, n)
        K, S = GF(p, n), level_set(F, p, eps, n)
        self.assertNotEqual(cert.R, ())
        self.assertEqual(cert.size_S, len(S))
        self.assertTrue(cert.verify(F))
        for k in range(cert.params.M):
            self.assertTrue(np.all(K.evaluate(hasse(cert.R, k, p), np.array(S)) == 0), f"order {k}")
        self.assertLessEqual(len(S) * cert.params.M, cert.deg_R)  # multiplicity count
        self.assertLessEqual(len(S), cert.bound)
        self.assertLess(cert.bound, p ** n)  # nontrivial
        return cert

    def test_p53(self):
        for eps in (1, -1):
            self.check(53, eps)

    def test_p101(self):
        self.check(101, 1)

    def test_extension_fields(self):
        for p, n in ((5, 2), (3, 3), (7, 2), (3, 4)):
            for eps in (1, -1):
                self.check(p, eps, n)

    def test_params_feasible(self):
        for p, n in ((53, 1), (101, 1), (211, 1), (3, 4), (5, 3)):
            P = choose_params(p, 3, n)
            self.assertGreater(P.unknowns, P.conditions)
            self.assertLess(P.M, P.q)


class Amplification(unittest.TestCase):
    """Bounds on a_{p^n} for growing n rule out real Frobenius roots, exactly."""

    def test_bound_is_sound(self):
        # the certified bound never contradicts the truth found by counting
        for p, n in ((5, 1), (5, 2), (3, 3), (7, 2), (3, 4)):
            self.assertLessEqual(abs(a_q(F, p, n)), a_q_bound(F, p, n))

    def test_candidates_are_exactly_the_real_root_traces(self):
        self.assertEqual(real_root_candidates(5, 5), (-5, 5))     # a^2 > 20, |a| <= 5
        self.assertEqual(real_root_candidates(7, 7), (-7, -6, 6, 7))
        self.assertEqual(real_root_candidates(3, 3), ())           # nothing to exclude

    def test_true_trace_survives_and_is_on_the_circle(self):
        for p, top in ((5, 3), (7, 2)):
            report = amplify(F, p, top)
            self.assertNotIn(a_p(F, p), report.excluded)
            self.assertLessEqual(a_p(F, p) ** 2, 4 * p)

    def test_conclusive_for_small_primes(self):
        # every real-root trace excluded => a_p^2 < 4p => |alpha| = sqrt(p), exactly
        for p, top in ((5, 3), (11, 2)):
            report = amplify(F, p, top)
            self.assertTrue(report.candidates)
            self.assertTrue(report.conclusive)

    def test_corrupted_certificate_is_rejected(self):
        cert = stepanov(F, 5, 1, 2)
        broken = type(cert)(cert.params, cert.eps, add(cert.R, (1,), 5), cert.size_S)
        self.assertFalse(broken.verify(F))

    def test_exclusions_are_witnessed(self):
        for p, top in ((5, 3), (7, 2)):
            report = amplify(F, p, top)
            for a, n in report.witnesses.items():
                self.assertGreater(abs(frobenius_traces(a, p, n)[n]), report.bounds[n])


if __name__ == "__main__":
    unittest.main()
