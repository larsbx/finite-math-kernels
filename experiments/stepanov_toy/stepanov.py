"""Stepanov's method for y^2 = f(x) over F_p.

A finite-field toy of the auxiliary-polynomial / lattice route to RH.

Setting.  p odd prime, f in F_p[x] squarefree of degree m, c = (p-1)/2,
g = f^c, so g(x) = chi(f(x)) (Euler). For eps in {+1,-1}:

    S_eps = { x in F_p : g(x) = eps }.

Auxiliary polynomial.

    R(x) = sum_{j<J} ( r_j(x) + s_j(x) g(x) ) x^{p j},   deg r_j, s_j < A.

For 0 < k < p the Hasse derivative kills x^{pj}, and on S_eps we have
x^p = x and f^c = eps. So for a in S_eps

    f(a)^k (D^k R)(a) = P_k(a),
    P_k = sum_j x^j ( f^k D^k r_j + eps * sum_i D^i s_j * f^i * h_{k-i} ),

with D^n(f^c) = f^{c-n} h_n. If P_k = 0 as a polynomial for every k < M,
then R vanishes to order >= M at every point of S_eps.

These are linear conditions on the coefficients of r_j, s_j. Their number
does not depend on S_eps, and this is the whole trick. If unknowns exceed
conditions, a nonzero solution exists, and

    M |S_eps| <= deg R <= p(J-1) + A - 1 + c m.

Optimising (J, M) gives |S_eps| <= p/2 + O_m(sqrt p): the "1/2" in the
exponent appears as a square root, as in Weil's |a_p| <= 2 sqrt p.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import reduce
from math import acos, comb, isqrt, sqrt

import numpy as np

Poly = tuple[int, ...]  # coefficients in F_p, low -> high, no trailing zeros


# --- polynomials over F_p (immutable tuples) --------------------------------

def norm(a, p: int) -> Poly:
    a = [x % p for x in a]
    while a and a[-1] == 0:
        a.pop()
    return tuple(a)


def deg(a: Poly) -> int:
    return len(a) - 1


def add(a: Poly, b: Poly, p: int) -> Poly:
    n = max(len(a), len(b))
    return norm(((a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(n)), p)


def scale(a: Poly, s: int, p: int) -> Poly:
    return norm((s * x for x in a), p)


def mul(a: Poly, b: Poly, p: int) -> Poly:
    if not a or not b:
        return ()
    return norm(np.convolve(np.array(a, dtype=np.int64), np.array(b, dtype=np.int64)).tolist(), p)


def shift(a: Poly, k: int) -> Poly:
    """a * x^k"""
    return (0,) * k + a if a else ()


def power(a: Poly, e: int, p: int) -> Poly:
    result, base = (1,), a
    while e:
        result, base, e = (mul(result, base, p) if e & 1 else result), mul(base, base, p), e >> 1
    return result


def hasse(a: Poly, k: int, p: int) -> Poly:
    """k-th Hasse derivative: x^n -> binom(n, k) x^(n-k)."""
    return norm((comb(n, k) * a[n] for n in range(k, len(a))), p)


def divexact(a: Poly, b: Poly, p: int) -> Poly:
    rem, inv = list(a), pow(b[-1], -1, p)
    q = [0] * max(len(a) - len(b) + 1, 0)
    for i in reversed(range(len(q))):
        t = rem[i + len(b) - 1] * inv % p
        q[i] = t
        for j, bj in enumerate(b):
            rem[i + j] = (rem[i + j] - t * bj) % p
    assert not any(rem), "division not exact"
    return norm(q, p)


def evaluate(a: Poly, x: int, p: int) -> int:
    return reduce(lambda acc, coef: (acc * x + coef) % p, reversed(a), 0)


# --- the curve y^2 = f(x) ---------------------------------------------------

def chi(z: int, p: int) -> int:
    """Legendre symbol, as an integer in {-1, 0, 1}."""
    e = pow(z % p, (p - 1) // 2, p)
    return -1 if e == p - 1 else e


def char_sum(f: Poly, p: int) -> int:
    return sum(chi(evaluate(f, x, p), p) for x in range(p))


def level_set(f: Poly, p: int, eps: int) -> tuple[int, ...]:
    return tuple(x for x in range(p) if chi(evaluate(f, x, p), p) == eps)


def a_p(f: Poly, p: int) -> int:
    """Trace of Frobenius for an elliptic curve: #E(F_p) = p + 1 - a_p."""
    return -char_sum(f, p)


def frobenius_angle(f: Poly, p: int) -> float:
    """alpha = sqrt(p) e^{i theta}: the normalised eigenvalue on the unit circle."""
    return acos(max(-1.0, min(1.0, a_p(f, p) / (2 * sqrt(p)))))


def a_p2_by_counting(f: Poly, p: int) -> int:
    """a_{p^2} by brute force over F_{p^2} = F_p[t]/(t^2 - n), n a non-residue."""
    n = next(z for z in range(2, p) if chi(z, p) == -1)

    def mul2(u, v):
        return ((u[0] * v[0] + n * u[1] * v[1]) % p, (u[0] * v[1] + u[1] * v[0]) % p)

    def pow2(u, e):
        r = (1, 0)
        while e:
            r, u, e = (mul2(r, u) if e & 1 else r), mul2(u, u), e >> 1
        return r

    def f_at(x):
        return reduce(lambda acc, coef: ((mul2(acc, x)[0] + coef) % p, mul2(acc, x)[1]), reversed(f), (0, 0))

    def chi2(z):
        if z == (0, 0):
            return 0
        return 1 if pow2(z, (p * p - 1) // 2) == (1, 0) else -1

    return -sum(chi2(f_at((u, v))) for u in range(p) for v in range(p))


# --- Stepanov ----------------------------------------------------------------

@dataclass(frozen=True)
class Params:
    p: int
    m: int
    J: int
    A: int
    M: int

    @property
    def c(self) -> int:
        return (self.p - 1) // 2

    def rows(self, k: int) -> int:
        """Number of coefficients of P_k: deg P_k <= (J-1) + (A-1) + k(m-1)."""
        return self.J + self.A - 1 + k * (self.m - 1)

    @property
    def unknowns(self) -> int:
        return 2 * self.J * self.A

    @property
    def conditions(self) -> int:
        return sum(self.rows(k) for k in range(self.M))

    @property
    def deg_bound(self) -> int:
        return self.p * (self.J - 1) + self.A - 1 + self.c * self.m

    @property
    def bound(self) -> int:
        return self.deg_bound // self.M


def choose_params(p: int, m: int) -> Params:
    """Minimise the a-priori bound subject to unknowns > conditions."""
    A = (p - m) // 2  # Stepanov's non-vanishing range: deg r_j, s_j < (p - m)/2
    feasible = (
        Params(p, m, J, A, M)
        for M in range(1, min(p, (p - 1) // 2 + 1))
        for J in range(1, M + 1)
    )
    return min((P for P in feasible if P.unknowns > P.conditions), key=lambda P: (P.bound, P.unknowns))


@dataclass(frozen=True)
class Certificate:
    params: Params
    eps: int
    R: Poly
    size_S: int

    @property
    def deg_R(self) -> int:
        return deg(self.R)

    @property
    def bound(self) -> int:
        return self.deg_R // self.params.M


def condition_matrix(f: Poly, P: Params, eps: int) -> np.ndarray:
    """Columns: coefficients of r_j (t < A) then s_j; rows: coefficients of P_0..P_{M-1}."""
    p, c, J, A, M = P.p, P.c, P.J, P.A, P.M
    g = power(f, c, p)
    fpow = [power(f, i, p) for i in range(M)]
    h = [divexact(hasse(g, n, p), power(f, c - n, p), p) for n in range(M)]
    offsets = np.cumsum([0] + [P.rows(k) for k in range(M)])
    mat = np.zeros((offsets[-1], P.unknowns), dtype=np.int64)
    for k in range(M):
        for t in range(A):
            mono = shift((1,), t)
            tr = mul(fpow[k], hasse(mono, k, p), p)
            ts = scale(reduce(lambda acc, i: add(acc, mul(mul(hasse(mono, i, p), fpow[i], p), h[k - i], p), p),
                              range(k + 1), ()), eps, p)
            for j in range(J):
                for col, tmpl in ((j * A + t, tr), (J * A + j * A + t, ts)):
                    if tmpl:
                        mat[offsets[k] + j: offsets[k] + j + len(tmpl), col] = tmpl
    return mat


def kernel(mat: np.ndarray, p: int):
    """Yield kernel vectors mod p (one per free column), via reduced row echelon form."""
    a = mat % p
    rows, cols = a.shape
    pivots, r = [], 0
    for col in range(cols):
        if r == rows:
            break
        nz = np.flatnonzero(a[r:, col])
        if nz.size == 0:
            continue
        i = r + nz[0]
        a[[r, i]] = a[[i, r]]
        a[r, col:] = a[r, col:] * pow(int(a[r, col]), -1, p) % p
        other = np.flatnonzero(a[:, col])
        other = other[other != r]
        a[np.ix_(other, range(col, cols))] = (a[np.ix_(other, range(col, cols))]
                                              - np.outer(a[other, col], a[r, col:])) % p
        pivots.append(col)
        r += 1
    pivot_set = set(pivots)
    for free in (c for c in range(cols) if c not in pivot_set):
        v = np.zeros(cols, dtype=np.int64)
        v[free] = 1
        v[pivots] = (-a[: len(pivots), free]) % p
        yield v


def assemble(f: Poly, P: Params, v: np.ndarray) -> Poly:
    p, J, A = P.p, P.J, P.A
    g = power(f, P.c, p)
    r = [norm(v[j * A:(j + 1) * A].tolist(), p) for j in range(J)]
    s = [norm(v[J * A + j * A: J * A + (j + 1) * A].tolist(), p) for j in range(J)]
    return reduce(lambda acc, j: add(acc, shift(add(r[j], mul(s[j], g, p), p), p * j), p), range(J), ())


def stepanov(f: Poly, p: int, eps: int, params: Params | None = None) -> Certificate:
    P = params or choose_params(p, deg(f))
    R = next(R for R in (assemble(f, P, v) for v in kernel(condition_matrix(f, P, eps), p)) if R)
    return Certificate(P, eps, R, len(level_set(f, p, eps)))


def a_p_bound(f: Poly, p: int) -> int:
    """|a_p| = | |S_-| - |S_+| | <= 2 B - (p - z), from |S_+-| <= B and |S_+| + |S_-| = p - z."""
    z = sum(evaluate(f, x, p) == 0 for x in range(p))
    B = max(stepanov(f, p, e).bound for e in (1, -1))
    return 2 * B - (p - z)
