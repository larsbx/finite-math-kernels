"""Stepanov's method for y^2 = f(x) over F_q, q = p^n, with the amplification step.

A finite-field toy of the auxiliary-polynomial / lattice route to RH.

Setting.  f in F_p[x] squarefree of degree m, q = p^n odd, c = (q-1)/2,
g = f^c, so g(x) = chi_q(f(x)) for x in F_q. For eps in {+1,-1}:

    S_eps = { x in F_q : g(x) = eps }.

Auxiliary polynomial.

    R(x) = sum_{j<J} ( r_j(x) + s_j(x) g(x) ) x^{q j},   deg r_j, s_j < A.

For 0 < k < q the Hasse derivative kills x^{qj} (Lucas), and on S_eps we have
x^q = x and f^c = eps. So for a in S_eps

    f(a)^k (D^k R)(a) = P_k(a),
    P_k = sum_j x^j ( f^k D^k r_j + eps * sum_i D^i s_j * f^i * h_{k-i} ),

with D^n(f^c) = f^{c-n} h_n. Requiring P_k = 0 for every k < M is a linear
system with coefficients in F_p. Its size does not depend on S_eps, and an
F_p solution is also an F_q solution. If unknowns exceed conditions,

    M |S_eps| <= deg R <= q(J-1) + A - 1 + c m,

which gives |S_eps| <= q/2 + O_m(sqrt q) and |a_q| <= U_n = 2B - q + m.

Amplification.  Let alpha, beta be the Frobenius roots: alpha + beta = a_p,
alpha beta = p (rationality of zeta; an input, not proved here), and
a_{p^n} = alpha^n + beta^n =: s_n, with s_n = a_p s_{n-1} - p s_{n-2}.

RH fails iff a_p^2 > 4p iff the roots are real with |alpha| > sqrt p. Each
such integer candidate a, with |a| <= U_1, is excluded once some n has
|s_n(a)| > U_n. If every candidate is excluded, a_p^2 < 4p, so alpha and
beta are complex conjugates with alpha beta = p, i.e. |alpha| = sqrt p.
All of this is exact integer arithmetic.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache, reduce
from itertools import product
from math import acos, comb, sqrt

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


# --- F_q, q = p^n -----------------------------------------------------------

class GF:
    """F_{p^n} = F_p[t]/(primitive modulus). Element <-> index sum d_i p^i of its
    coordinates in the basis 1, t, ..., t^{n-1}, so the integer c < p is the
    constant c. Multiplication via exp/log tables of the primitive element t."""

    def __init__(self, p: int, n: int):
        self.p, self.n, self.q = p, n, p ** n
        weights = p ** np.arange(n)
        digits = (np.arange(self.q)[:, None] // weights) % p
        self.add_table = ((digits[:, None, :] + digits[None, :, :]) % p) @ weights
        self.exp, self.log = self._tables(weights)

    def _tables(self, weights):
        p, n, q = self.p, self.n, self.q

        def times_t(d, tail):
            top = d[-1]
            return tuple((lo - top * c) % p for lo, c in zip((0,) + d[:-1], tail))

        one = (1,) + (0,) * (n - 1)
        for tail in product(range(p), repeat=n):  # modulus x^n + sum tail_i x^i
            if tail[0] == 0:
                continue
            powers = list(reduce(lambda acc, _: acc + [times_t(acc[-1], tail)], range(q - 2), [one]))
            idx = np.array([int(np.dot(d, weights)) for d in powers])
            if len(set(idx.tolist())) == q - 1 and times_t(powers[-1], tail) == one:
                log = np.full(q, -1, dtype=np.int64)
                log[idx] = np.arange(q - 1)
                return idx, log
        raise ValueError("no primitive modulus found")

    def add(self, a, b):
        return self.add_table[a, b]

    def mul(self, a, b):
        a, b = np.asarray(a), np.asarray(b)
        out = self.exp[(self.log[a] + self.log[b]) % (self.q - 1)]
        return np.where((a == 0) | (b == 0), 0, out)

    def pow(self, a, e: int):
        a = np.asarray(a)
        return np.where(a == 0, 0 if e else 1, self.exp[(self.log[a] * e) % (self.q - 1)])

    def chi(self, a):
        """Quadratic character: 0 at 0, else (-1)^log."""
        a = np.asarray(a)
        return np.where(a == 0, 0, 1 - 2 * (self.log[a] % 2))

    def evaluate(self, poly: Poly, xs):
        """Evaluate an F_p-polynomial at an array of F_q points (Horner)."""
        xs = np.asarray(xs)
        return reduce(lambda acc, coef: self.add(self.mul(acc, xs), coef), reversed(poly), np.zeros_like(xs))


@cache
def field(p: int, n: int) -> GF:
    return GF(p, n)


# --- the curve y^2 = f(x) ---------------------------------------------------

def chi_values(f: Poly, p: int, n: int = 1) -> np.ndarray:
    K = field(p, n)
    return K.chi(K.evaluate(f, np.arange(K.q)))


def char_sum(f: Poly, p: int, n: int = 1) -> int:
    return int(chi_values(f, p, n).sum())


def level_set(f: Poly, p: int, eps: int, n: int = 1) -> tuple[int, ...]:
    return tuple(np.flatnonzero(chi_values(f, p, n) == eps).tolist())


def a_q(f: Poly, p: int, n: int) -> int:
    """Trace of Frobenius over F_{p^n}, by counting: #E(F_q) = q + 1 - a_q."""
    return -char_sum(f, p, n)


def a_p(f: Poly, p: int) -> int:
    return a_q(f, p, 1)


def frobenius_angle(f: Poly, p: int) -> float:
    """alpha = sqrt(p) e^{i theta}: the normalised eigenvalue on the unit circle (plotting only)."""
    return acos(max(-1.0, min(1.0, a_p(f, p) / (2 * sqrt(p)))))


def frobenius_traces(a: int, p: int, top: int) -> tuple[int, ...]:
    """s_0..s_top for the roots of x^2 - a x + p: s_n = a s_{n-1} - p s_{n-2}."""
    return tuple(reduce(lambda s, _: s + [a * s[-1] - p * s[-2]], range(top - 1), [2, a]))[: top + 1]


# --- Stepanov ----------------------------------------------------------------

@dataclass(frozen=True)
class Params:
    p: int
    n: int
    m: int
    J: int
    A: int
    M: int

    @property
    def q(self) -> int:
        return self.p ** self.n

    @property
    def c(self) -> int:
        return (self.q - 1) // 2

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
        return self.q * (self.J - 1) + self.A - 1 + self.c * self.m

    @property
    def bound(self) -> int:
        return self.deg_bound // self.M


def choose_params(p: int, m: int, n: int = 1) -> Params | None:
    """Minimise the a-priori bound subject to unknowns > conditions; None if infeasible."""
    q = p ** n
    A = (q - m) // 2  # Stepanov's non-vanishing range: deg r_j, s_j < (q - m)/2
    feasible = [P for M in range(1, min(q, (q - 1) // 2 + 1))
                for J in range(1, M + 1)
                for P in (Params(p, n, m, J, A, M),)
                if A > 0 and P.unknowns > P.conditions]
    return min(feasible, key=lambda P: (P.bound, P.unknowns), default=None)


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

    def verify(self, f: Poly) -> bool:
        """R != 0 and (x - a)^M | R for every a in S_eps, checked by Hasse derivatives in F_q."""
        P = self.params
        K, S = field(P.p, P.n), np.array(level_set(f, P.p, self.eps, P.n), dtype=np.int64)
        return bool(self.R) and len(S) == self.size_S and all(
            np.all(K.evaluate(hasse(self.R, k, P.p), S) == 0) for k in range(P.M))


def condition_matrix(f: Poly, P: Params, eps: int) -> np.ndarray:
    """Columns: coefficients of r_j (t < A) then s_j; rows: coefficients of P_0..P_{M-1}."""
    p, c, J, A, M = P.p, P.c, P.J, P.A, P.M
    g = power(f, c, p)
    fpow = [power(f, i, p) for i in range(M)]
    h = [divexact(hasse(g, k, p), power(f, c - k, p), p) for k in range(M)]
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
    return reduce(lambda acc, j: add(acc, shift(add(r[j], mul(s[j], g, p), p), P.q * j), p), range(J), ())


@cache
def stepanov(f: Poly, p: int, eps: int, n: int = 1, params: Params | None = None) -> Certificate:
    P = params or choose_params(p, deg(f), n)
    if P is None:
        raise ValueError(f"no feasible Stepanov parameters for q = {p}^{n}")
    R = next(R for R in (assemble(f, P, v) for v in kernel(condition_matrix(f, P, eps), p)) if R)
    cert = Certificate(P, eps, R, len(level_set(f, p, eps, n)))
    if not cert.verify(f):
        raise AssertionError(f"Stepanov certificate failed verification for q = {p}^{n}, eps = {eps}")
    return cert


# --- amplification -----------------------------------------------------------

def a_q_bound(f: Poly, p: int, n: int = 1) -> int:
    """U_n >= |a_{p^n}|, without point counting:
    |a_q| = | |S_-| - |S_+| | <= 2B - (q - z) <= 2B - q + m, from |S_+-| <= B and
    |S_+| + |S_-| = q - z, z <= m; capped by the trivial |a_q| <= q."""
    q, m = p ** n, deg(f)
    if choose_params(p, m, n) is None:
        return q
    B = max(stepanov(f, p, e, n).bound for e in (1, -1))
    return min(q, 2 * B - q + m)


def real_root_candidates(p: int, U: int) -> tuple[int, ...]:
    """Integer traces a with |a| <= U whose Frobenius roots would be real (a^2 > 4p)."""
    return tuple(a for a in range(-U, U + 1) if a * a > 4 * p)


@dataclass(frozen=True)
class Amplification:
    p: int
    bounds: dict[int, int]       # n -> U_n
    candidates: tuple[int, ...]
    witnesses: dict[int, int]    # excluded a -> n with |s_n(a)| > U_n

    @property
    def excluded(self) -> tuple[int, ...]:
        return tuple(sorted(self.witnesses))

    @property
    def survivors(self) -> tuple[int, ...]:
        return tuple(a for a in self.candidates if a not in self.witnesses)

    @property
    def conclusive(self) -> bool:
        """True iff every real-root trace is excluded, i.e. a_p^2 < 4p: |alpha| = sqrt p."""
        return not self.survivors

    def radius_bound(self, n: int) -> float:
        """Display only: |alpha| / sqrt(p) <= this, from |alpha|^n - (p/|alpha|)^n <= U_n."""
        U, pn = self.bounds[n], self.p ** n
        return ((U + sqrt(U * U + 4 * pn)) / 2) ** (1 / n) / sqrt(self.p)


def amplify(f: Poly, p: int, top: int) -> Amplification:
    bounds = {n: a_q_bound(f, p, n) for n in range(1, top + 1)}
    candidates = real_root_candidates(p, bounds[1])
    witnesses = {a: n for a in candidates
                 for s in (frobenius_traces(a, p, top),)
                 for n in (next((n for n in range(1, top + 1) if abs(s[n]) > bounds[n]), None),)
                 if n is not None}
    return Amplification(p, bounds, candidates, witnesses)
