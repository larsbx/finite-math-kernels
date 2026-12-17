"""Specification of the toy, written before the implementation.

Run:  python3 -m unittest -v
"""
import unittest
import unittest.mock

import numpy as np

import stepanov as stepanov_module
from stepanov import (
    add, deg, evaluate, gcd, is_primitive, hasse, mul, norm, poly_divmod, power, powmod, shift, level_polynomial, Certificate,
    GF, a_q, char_sum, level_set, a_p, frobenius_angle, squarefree,
    Params, choose_params, stepanov,
    genus, complete, power_sums, l_polynomial, weil_box, is_weil,
    a_q_bound, a_q_bound_theorem, amplify,
    kernel, condition_matrix, ConditionRows, row_spans, HAVE_FLINT, certified_capacity, certified_params, fits,
)

F = (1, 1, 0, 1)              # x^3 + x + 1          genus 1, squarefree for p != 2, 31
G2 = (1, 0, 0, 0, 2, 1)       # x^5 + 2x^4 + 1      genus 2, squarefree at 3, 5, 7, 11, 13
G3 = (1, 0, 0, 0, 0, 0, 1, 1) # x^7 + x^6 + 1       genus 3, squarefree at 3, 5, 7
Q4 = (0, 1, 0, 1, 1)          # u^4 + u^3 + u        = F under x = 1/u, y = v/u^2
S6 = (1, 1, 0, 0, 0, 0, 2)    # 2x^6 + x + 1         genus 2, even degree, lc = 2


def odd_to_even(f):
    """x^3 + a x^2 + b x + c  ->  u^4 f(1/u) = c u^4 + b u^3 + a u^2 + u: the same curve."""
    c, b, a, _ = f
    return (0, 1, a, b, c)


def elliptic_product(a: int, b: int, p: int) -> tuple[int, int]:
    """Free half of (1 + aT + pT^2)(1 + bT + pT^2)."""
    return (a + b, 2 * p + a * b)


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


class FlintPolynomials(unittest.TestCase):
    """F_p[x] through FLINT agrees with the numpy path coefficient for coefficient."""

    @unittest.skipUnless(HAVE_FLINT, "python-flint not installed")
    def test_flint_and_numpy_agree(self):
        rng = np.random.default_rng(5)
        for p in (3, 5, 7, 53):
            a, b = (norm(rng.integers(0, p, n).tolist() + [1], p) for n in (300, 120))
            results = []
            for work in (10 ** 18, -1):  # numpy only, then FLINT always
                with unittest.mock.patch.object(stepanov_module, "FLINT_POLY_WORK", work):
                    results.append((mul(a, b, p), poly_divmod(a, b, p), gcd(mul(a, b, p), mul(b, b, p), p),
                                    powmod((0, 1), p ** 3, a, p)))
            self.assertEqual(results[0], results[1])


class FiniteField(unittest.TestCase):
    fields = ((3, 1), (3, 2), (3, 3), (5, 2), (7, 2), (2, 4))

    def test_modulus_is_primitive_and_found_exactly(self):
        # Conway-free check: the modulus that GF picked generates F_q^* (exp hits every unit once)
        for p, n in ((3, 4), (5, 2), (5, 7), (7, 3)):
            K = GF(p, n)
            self.assertEqual(sorted(K.exp.tolist()), list(range(1, p ** n)))
        self.assertTrue(is_primitive((2, 1, 1), 3))          # x^2 + x + 2 over F_3
        self.assertFalse(is_primitive((1, 0, 1), 3))         # x^2 + 1: irreducible, order 4 < 8
        self.assertFalse(is_primitive((2, 0, 1), 3))         # x^2 + 2 = (x - 1)(x + 1)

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
        # input check: a_{p^n} = sum alpha_i^n with the functional equation.
        # L is fixed by counts for n <= g; counting beyond g must agree with Newton.
        for f, cases in ((F, ((3, 5), (5, 4), (7, 3), (11, 2))),
                         (G2, ((3, 5), (5, 4), (7, 3))),
                         (G3, ((3, 6), (5, 4)))):
            for p, top in cases:
                s = power_sums(l_polynomial(f, p), p, top)
                self.assertEqual(tuple(a_q(f, p, n) for n in range(1, top + 1)), s, (f, p))

    def test_true_l_polynomials_satisfy_rh(self):
        # Weil's theorem, as a check on is_weil and on the counts
        for f, primes in ((F, (5, 7, 11, 13)), (G2, (3, 5, 7, 11, 13)), (G3, (3, 5, 7))):
            for p in primes:
                self.assertTrue(is_weil(l_polynomial(f, p), p), (f, p))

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


class ExactRH(unittest.TestCase):
    """is_weil decides 'all roots of P on |x| = sqrt p' exactly (Sturm in Q(sqrt p))."""

    def test_genus_one_is_hasse(self):
        for p in (3, 5, 7, 11):
            for a in range(-2 * p, 2 * p + 1):
                self.assertEqual(is_weil((-a,), p), a * a <= 4 * p, (p, a))

    def test_products_of_elliptic_factors(self):
        p = 5
        for a in range(-6, 7):
            for b in range(-6, 7):
                self.assertEqual(is_weil(elliptic_product(a, b, p), p), a * a <= 4 * p and b * b <= 4 * p, (a, b))

    def test_boundary_roots(self):
        # L = (1 - pT^2)^2: alpha = +-sqrt p, on the circle; h = t^2 - 4p
        for p in (3, 5, 7):
            self.assertTrue(is_weil((0, -2 * p), p))
            self.assertFalse(is_weil((0, -2 * p - 1), p))

    def test_complete_and_power_sums(self):
        self.assertEqual(complete((3, 4), 5), (1, 3, 4, 15, 25))
        self.assertEqual(power_sums((-3,), 5, 3), (3, -1, -18))  # x^2 - 3x + 5

    def test_box_contains_truth_and_respects_bounds(self):
        for f, p in ((G2, 5), (G3, 3)):
            g, U = genus(f), {n: a_q_bound_theorem(f, p, n) for n in range(1, 4)}
            box = set(weil_box(p, U, g))
            self.assertIn(l_polynomial(f, p), box)
            for c in box:
                self.assertTrue(all(abs(s) <= U[n] for n, s in enumerate(power_sums(c, p, g), 1)))

    def test_genus_of_odd_and_even_models(self):
        self.assertEqual((genus(F), genus(G2), genus(G3)), (1, 2, 3))
        self.assertEqual((genus(Q4), genus(S6), genus((1,) * 9)), (1, 2, 3))
        for bad in ((1, 0, 1), (1, 1)):
            with self.assertRaises(ValueError):
                genus(bad)


class EvenDegree(unittest.TestCase):
    """deg f = 2g + 2: 1 + chi_q(lc) points at infinity, a_q = -sum chi - chi_q(lc)."""

    def test_same_curve_same_traces(self):
        # x^3 + x + c and c u^4 + u^3 + u are one curve: a_q agrees for all n,
        # including a non-square c, where chi_q(c) = chi_p(c)^n alternates with n
        for f, p in ((F, 5), (F, 7), ((2, 1, 0, 1), 5), ((3, 1, 0, 1), 7), ((2, 1, 0, 1), 11)):
            g = odd_to_even(f)
            self.assertTrue(squarefree(f, p) and squarefree(g, p), (f, p))
            for n in range(1, 5 if p < 11 else 3):
                self.assertEqual(a_q(g, p, n), a_q(f, p, n), (f, p, n))

    def test_twist_by_leading_coefficient(self):
        # y^2 = c f(x) is the quadratic twist: a_q(c f) = chi_q(c) a_q(f), infinity term included
        p = 5
        for n in (1, 2, 3):
            self.assertEqual(a_q(tuple(2 * x % p for x in S6), p, n), (-1) ** n * a_q(S6, p, n))

    def test_rationality_for_sextic(self):
        for p, top in ((3, 5), (5, 4), (7, 3)):
            if squarefree(S6, p):
                s = power_sums(l_polynomial(S6, p), p, top)
                self.assertEqual(tuple(a_q(S6, p, n) for n in range(1, top + 1)), s, p)
                self.assertTrue(is_weil(l_polynomial(S6, p), p))

    def test_stepanov_and_bounds(self):
        for f, p, n in ((S6, 3, 4), (Q4, 5, 2)):
            for eps in (1, -1):
                Stepanov.check(self, p, eps, n, f)
            truth = abs(a_q(f, p, n))
            self.assertLessEqual(truth, a_q_bound(f, p, n))
            self.assertLessEqual(truth, a_q_bound_theorem(f, p, n))

    def test_amplification_conclusive(self):
        for f, p, top in ((Q4, 5, 20), (S6, 5, 60), (S6, 7, 60)):
            report = amplify(f, p, top, bound=a_q_bound_theorem)
            self.assertTrue(report.candidates)
            self.assertTrue(report.conclusive, (f, p, report.survivors))
            self.assertNotIn(l_polynomial(f, p), report.witnesses)


class Stepanov(unittest.TestCase):
    """The auxiliary polynomial: nonzero, vanishing to order M on S, degree-bounded."""

    def check(self, p, eps, n=1, f=F):
        cert = stepanov(f, p, eps, n)
        K, S = GF(p, n), level_set(f, p, eps, n)
        self.assertNotEqual(cert.R, ())
        self.assertEqual(cert.size_S, len(S))
        self.assertTrue(cert.verify(f))
        for k in range(cert.params.M):
            self.assertTrue(np.all(K.evaluate(hasse(cert.R, k, p), np.array(S)) == 0), f"order {k}")
        self.assertLessEqual(len(S) * cert.params.M, cert.deg_R)  # multiplicity count
        self.assertLessEqual(len(S), cert.bound)
        self.assertLess(cert.bound, p ** n)  # nontrivial
        return cert

    def test_level_polynomial_has_roots_exactly_S(self):
        for f, p, n in ((F, 5, 2), (G2, 3, 4), (S6, 3, 3), (F, 53, 1)):
            for eps in (1, -1):
                V, S = level_polynomial(f, p, eps, n), level_set(f, p, eps, n)
                self.assertEqual(deg(V), len(S))
                self.assertTrue(np.all(GF(p, n).evaluate(V, np.array(S)) == 0))

    def test_verify_rejects_a_perturbed_certificate(self):
        cert = stepanov(G2, 3, 1, 4)
        for R in (add(cert.R, (1,), 3), cert.R[:-1], ()):
            self.assertFalse(Certificate(cert.params, 1, norm(R, 3), cert.size_S).verify(G2))
        self.assertFalse(Certificate(cert.params, 1, cert.R, cert.size_S + 1).verify(G2))

    def test_p53(self):
        for eps in (1, -1):
            self.check(53, eps)

    def test_p101(self):
        self.check(101, 1)

    def test_extension_fields(self):
        for p, n in ((5, 2), (3, 3), (7, 2), (3, 4)):
            for eps in (1, -1):
                self.check(p, eps, n)

    def test_higher_genus(self):
        for f, p, n in ((G2, 3, 4), (G2, 5, 3), (G3, 3, 5)):
            for eps in (1, -1):
                self.check(p, eps, n, f)

    def test_fast_params_match_exhaustive_search(self):
        for p, m, n in ((53, 3, 1), (101, 3, 1), (3, 5, 5), (5, 5, 3), (7, 3, 3), (3, 7, 5)):
            q, A = p ** n, (p ** n - m) // 2
            brute = min((P for M in range(1, min(q, (q - 1) // 2 + 1)) for J in range(1, M + 1)
                         for P in (Params(p, n, m, J, A, M),) if P.unknowns > P.conditions),
                        key=lambda P: (P.bound, P.unknowns))
            self.assertEqual(choose_params(p, m, n), brute)

    def test_squarefree(self):
        self.assertTrue(squarefree(F, 5))
        self.assertFalse(squarefree(F, 31))                 # disc = -31
        self.assertFalse(squarefree((1, 2, 1), 7))          # (x + 1)^2

    def test_params_feasible(self):
        for p, n in ((53, 1), (101, 1), (211, 1), (3, 4), (5, 3)):
            P = choose_params(p, 3, n)
            self.assertGreater(P.unknowns, P.conditions)
            self.assertLess(P.M, P.q)


class Backends(unittest.TestCase):
    """The kernel mod p from numpy, FLINT and frontal elimination: different bases, same space."""

    def kernels(self, mat, p, backend, **opts):
        vs = list(kernel(mat, p, backend, **opts))
        for v in vs:
            self.assertTrue(np.any(v % p))
            self.assertTrue(np.all((np.asarray(mat, dtype=np.int64) @ v.astype(np.int64)) % p == 0))
        return vs

    def test_numpy_kernel_is_valid(self):
        rng = np.random.default_rng(1)
        for p, rows, cols in ((5, 30, 40), (7, 12, 13), (3, 50, 50)):
            mat = rng.integers(0, p, (rows, cols))
            self.kernels(mat, p, "numpy")

    def test_frontal_kernel_matches_dense_dimension(self):
        # random banded and dense matrices, zero rows, small blocks forcing many fronts
        rng = np.random.default_rng(3)
        band = lambda p, rows, cols, w: np.array(
            [[rng.integers(0, p) if 0 <= c - r * cols // rows < w else 0 for c in range(cols)]
             for r in range(rows)])
        cases = [(5, band(5, 40, 60, 9)), (3, band(3, 70, 70, 5)), (7, rng.integers(0, 7, (25, 30))),
                 (3, np.zeros((4, 6), dtype=np.int64)),
                 (13, condition_matrix(F, choose_params(13, 3, 2), 1))]
        for p, mat in cases:
            for block in (4, 16, 512):
                self.assertEqual(len(self.kernels(mat, p, "frontal", block=block)),
                                 len(self.kernels(mat, p, "numpy")), (p, mat.shape, block))

    def test_condition_rows_serve_the_matrix_band_by_band(self):
        # blocks equal the dense matrix; spans cover every nonzero entry
        for f, p, n in ((F, 13, 2), (G2, 3, 4), (S6, 3, 4)):
            src = ConditionRows.build(f, choose_params(p, len(f) - 1, n), 1)
            mat = src.dense().astype(np.int64)
            rows = np.arange(0, mat.shape[0], 7)
            self.assertTrue(np.array_equal(src.block(rows, 5, mat.shape[1] - 3), mat[rows, 5:-3]))
            first, last = src.spans()
            nz_first, nz_last = row_spans(mat)
            has = nz_first >= 0
            self.assertTrue(np.all(first[has] <= nz_first[has]) and np.all(last[has] >= nz_last[has]))

    def test_frontal_streams_rows_without_the_matrix(self):
        for f, p, n in ((F, 13, 2), (G2, 3, 4)):
            src = ConditionRows.build(f, choose_params(p, len(f) - 1, n), -1)
            mat = src.dense()
            V = kernel(src, p, "frontal", block=64)
            self.assertEqual(len(V), len(kernel(mat, p, "numpy")))
            self.assertTrue(np.all((mat.astype(np.int64) @ V.T.astype(np.int64)) % p == 0))

    def test_frontal_certificates_verify_and_match(self):
        # the least-degree choice makes R independent of the backend
        for f, p, n in ((F, 5, 2), (G2, 3, 4), (S6, 3, 4)):
            for eps in (1, -1):
                cert = stepanov(f, p, eps, n, backend="frontal")
                self.assertTrue(cert.verify(f))
                self.assertEqual(cert.R, stepanov(f, p, eps, n, backend="numpy").R)

    @unittest.skipUnless(HAVE_FLINT, "python-flint not installed")
    def test_backends_agree_on_dimension(self):
        rng = np.random.default_rng(2)
        cases = [(5, rng.integers(0, 5, (30, 40))), (3, rng.integers(0, 3, (50, 50))),
                 (13, condition_matrix(F, choose_params(13, 3, 2), 1))]
        for p, mat in cases:
            self.assertEqual(len(self.kernels(mat, p, "numpy")), len(self.kernels(mat, p, "flint")))

    @unittest.skipUnless(HAVE_FLINT, "python-flint not installed")
    def test_flint_certificates_verify(self):
        for f, p, n in ((F, 5, 2), (G2, 3, 4), (S6, 3, 4)):
            for eps in (1, -1):
                cert = stepanov(f, p, eps, n, backend="flint")
                self.assertTrue(cert.verify(f))
                self.assertLessEqual(cert.size_S, cert.bound)

    def test_certified_params_fit_the_budget(self):
        # within budget: the a-priori optimum; past it: a smaller (A, M) that fits, still nontrivial
        self.assertEqual(certified_params(3, 5, 8), choose_params(3, 5, 8))
        for p, n in ((5, 6), (3, 9)):
            best, P = choose_params(p, 5, n), certified_params(p, 5, n)
            self.assertFalse(fits(best))
            self.assertTrue(fits(P))
            self.assertLess(2 * (P.A - 1) + 5, p ** n)          # Stepanov's range
            self.assertGreater(P.unknowns, P.conditions)        # a nonzero kernel exists
            self.assertLess(best.bound, P.bound)
            self.assertLess(P.bound, p ** n)

    def test_without_parameters_the_certified_tier_is_trivial(self):
        # sound but useless: the certified tier never guesses past what it computed
        self.assertIsNone(certified_params(3, 5, 1))
        self.assertEqual(a_q_bound(G2, 3, 1), 3)


class Amplification(unittest.TestCase):
    """Bounds on a_{p^n} for growing n exclude every RH-violating L-polynomial, exactly."""

    def test_bounds_are_sound(self):
        # neither tier contradicts the truth found by counting
        for f, cases in ((F, ((5, 1), (5, 2), (3, 3), (7, 2), (3, 4))), (G2, ((3, 3), (5, 2), (3, 4)))):
            for p, n in cases:
                truth = abs(a_q(f, p, n))
                self.assertLessEqual(truth, a_q_bound(f, p, n))
                self.assertLessEqual(truth, a_q_bound_theorem(f, p, n))

    def test_certified_tier_never_weaker_than_needed(self):
        # a computed certificate can only improve on the parameter count
        for p, n in ((5, 2), (3, 4), (53, 1)):
            self.assertLessEqual(a_q_bound(F, p, n), a_q_bound_theorem(F, p, n))

    def test_genus_one_candidates_are_the_real_root_traces(self):
        # c_1 = -a_p; non-Weil iff a^2 > 4p
        self.assertEqual(set(amplify(F, 5, 3).candidates), {(-5,), (5,)})
        self.assertEqual(set(amplify(F, 7, 3).candidates), {(-7,), (-6,), (6,), (7,)})
        self.assertEqual(amplify(F, 3, 3).candidates, ())

    def test_certified_tier_conclusive_in_genus_one(self):
        for p, top in ((5, 3), (11, 2)):
            report = amplify(F, p, top)
            self.assertTrue(report.candidates)
            self.assertTrue(report.conclusive)

    def test_theorem_tier_conclusive_in_genus_two_and_three(self):
        for f, p, top in ((G2, 3, 60), (G2, 5, 60), (G2, 7, 60), (G3, 3, 100)):
            report = amplify(f, p, top, bound=a_q_bound_theorem)
            self.assertTrue(report.candidates)
            self.assertTrue(report.conclusive, (f, p, report.survivors))

    def test_certified_tier_inconclusive_in_genus_two_is_reported(self):
        report = amplify(G2, 3, 5)
        self.assertFalse(report.conclusive)
        self.assertTrue(all(not is_weil(c, 3) for c in report.survivors))

    def test_truth_is_never_excluded(self):
        for f, p, top, bound in ((F, 5, 3, a_q_bound), (G2, 5, 60, a_q_bound_theorem), (G3, 3, 100, a_q_bound_theorem)):
            report = amplify(f, p, top, bound=bound)
            self.assertNotIn(l_polynomial(f, p), report.witnesses)

    def test_exclusions_are_witnessed(self):
        for f, p, top, bound in ((F, 7, 3, a_q_bound), (G2, 5, 60, a_q_bound_theorem)):
            report = amplify(f, p, top, bound=bound)
            for c, n in report.witnesses.items():
                self.assertGreater(abs(power_sums(c, p, n)[-1]), report.bounds[n])

    def test_corrupted_certificate_is_rejected(self):
        cert = stepanov(F, 5, 1, 2)
        broken = type(cert)(cert.params, cert.eps, add(cert.R, (1,), 5), cert.size_S)
        self.assertFalse(broken.verify(F))

    def test_rejects_singular_curves(self):
        with self.assertRaises(ValueError):
            amplify(F, 31, 2)


if __name__ == "__main__":
    unittest.main()
