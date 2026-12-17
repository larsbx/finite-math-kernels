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
from itertools import count, islice, product
from fractions import Fraction
from math import acos, comb, isqrt, sqrt

import numpy as np

try:  # optional: FLINT's nmod_mat nullspace, exact mod p, for the certified tier
    import flint
    HAVE_FLINT = True
except ImportError:  # pragma: no cover - depends on the environment
    flint = None
    HAVE_FLINT = False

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


FLINT_POLY_WORK = 10 ** 7  # above this many coefficient products, F_p[x] runs in FLINT (exact either way)


def _flint_poly(a: Poly, p: int):
    return flint.nmod_poly(list(a), p)


def _from_flint_poly(x, p: int) -> Poly:
    return norm([int(c) for c in x.coeffs()], p)


def _use_flint(work: int) -> bool:
    return HAVE_FLINT and work > FLINT_POLY_WORK


def mul(a: Poly, b: Poly, p: int) -> Poly:
    if not a or not b:
        return ()
    if _use_flint(len(a) * len(b)):
        return _from_flint_poly(_flint_poly(a, p) * _flint_poly(b, p), p)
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


def poly_divmod(a: Poly, b: Poly, p: int) -> tuple[Poly, Poly]:
    """Long division in F_p[x]; one numpy row operation per quotient coefficient."""
    if not b:
        raise ZeroDivisionError("division by the zero polynomial")
    if _use_flint(max(len(a) - len(b) + 1, 0) * len(b)):
        q, r = divmod(_flint_poly(a, p), _flint_poly(b, p))
        return _from_flint_poly(q, p), _from_flint_poly(r, p)
    rem, bb, inv = np.array(a, dtype=np.int64) % p, np.array(b, dtype=np.int64), pow(b[-1], -1, p)
    q = np.zeros(max(len(a) - len(b) + 1, 0), dtype=np.int64)
    for i in reversed(range(len(q))):
        t = rem[i + len(b) - 1] * inv % p
        if t:
            q[i] = t
            rem[i: i + len(b)] = (rem[i: i + len(b)] - t * bb) % p
    return norm(q.tolist(), p), norm(rem[: len(b) - 1].tolist(), p)


def divexact(a: Poly, b: Poly, p: int) -> Poly:
    q, r = poly_divmod(a, b, p)
    assert not r, "division not exact"
    return q


def remainder(a: Poly, b: Poly, p: int) -> Poly:
    return poly_divmod(a, b, p)[1]


def gcd(a: Poly, b: Poly, p: int) -> Poly:
    """Monic gcd in F_p[x]."""
    if _use_flint(len(a) * len(b)):
        return _from_flint_poly(_flint_poly(a, p).gcd(_flint_poly(b, p)), p) if a or b else ()
    while b:
        a, b = b, remainder(a, b, p)
    return scale(a, pow(a[-1], -1, p), p) if a else ()


def powmod(a: Poly, e: int, mod: Poly, p: int) -> Poly:
    result, base = remainder((1,), mod, p), remainder(a, mod, p)
    while e:
        result, base, e = (remainder(mul(result, base, p), mod, p) if e & 1 else result), \
            remainder(mul(base, base, p), mod, p), e >> 1
    return result


def squarefree(f: Poly, p: int) -> bool:
    """gcd(f, f') = 1 over F_p (so y^2 = f(x) is smooth in the affine plane)."""
    return deg(gcd(f, hasse(f, 1, p), p)) == 0


def evaluate(a: Poly, x: int, p: int) -> int:
    return reduce(lambda acc, coef: (acc * x + coef) % p, reversed(a), 0)


# --- F_q, q = p^n -----------------------------------------------------------

def prime_factors(n: int) -> tuple[int, ...]:
    out, d = [], 2
    while d * d <= n:
        if n % d == 0:
            out.append(d)
            while n % d == 0:
                n //= d
        d += 1
    return tuple(out + ([n] if n > 1 else []))


def is_primitive(mod: Poly, p: int) -> bool:
    """mod monic of degree n is primitive: irreducible (gcd(x^{p^i} - x, mod) = 1 for
    i <= n/2) and x has order p^n - 1 (x^{(q-1)/r} != 1 for every prime r | q - 1)."""
    n, x = deg(mod), (0, 1)
    q = p ** n
    irreducible = all(deg(gcd(add(powmod(x, p ** i, mod, p), (0, p - 1), p), mod, p)) == 0
                      for i in range(1, n // 2 + 1))
    return irreducible and all(powmod(x, (q - 1) // r, mod, p) != (1,) for r in prime_factors(q - 1))


class GF:
    """F_{p^n} = F_p[t]/(primitive modulus). Element <-> index sum d_i p^i of its
    coordinates in the basis 1, t, ..., t^{n-1}, so the integer c < p is the
    constant c. Multiplication via exp/log tables of the primitive element t."""

    def __init__(self, p: int, n: int):
        self.p, self.n, self.q = p, n, p ** n
        self.weights = p ** np.arange(n)
        self.digits = (np.arange(self.q)[:, None] // self.weights) % p  # O(q n), no q^2 table
        self.exp, self.log = self._tables(self.weights)

    def _tables(self, weights):
        p, n, q = self.p, self.n, self.q

        def times_t(d, tail):
            top = d[-1]
            return tuple((lo - top * c) % p for lo, c in zip((0,) + d[:-1], tail))

        one = (1,) + (0,) * (n - 1)
        for tail in product(range(p), repeat=n):  # modulus x^n + sum tail_i x^i
            if tail[0] == 0 or not is_primitive(tuple(t % p for t in tail) + (1,), p):
                continue
            powers = [one]
            for _ in range(q - 2):
                powers.append(times_t(powers[-1], tail))
            idx = np.array(powers, dtype=np.int64) @ weights
            log = np.full(q, -1, dtype=np.int64)
            log[idx] = np.arange(q - 1)
            return idx, log
        raise ValueError("no primitive modulus found")

    def add(self, a, b):
        return ((self.digits[a] + self.digits[b]) % self.p) @ self.weights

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


def level_polynomial(f: Poly, p: int, eps: int, n: int = 1) -> Poly:
    """prod_{a in S_eps} (x - a), in F_p[x]: S_eps is the set of F_q-roots of f^c - eps,
    so it is gcd(x^q - x, f^c - eps): squarefree, since x^q - x is."""
    g = add(power(f, (p ** n - 1) // 2, p), (-eps % p,), p)
    return gcd(g, add(powmod((0, 1), p ** n, g, p), (0, p - 1), p), p)


def points_at_infinity_excess(f: Poly, p: int, n: int) -> int:
    """#(points at infinity) - 1 on the smooth model: 0 for odd deg f, chi_q(lc) for even.
    For lc in F_p, chi_q(lc) = chi_p(lc)^n since (q-1)/(p-1) = 1 + p + ... + p^{n-1} = n mod 2."""
    return int(field(p, 1).chi(f[-1])) ** n if deg(f) % 2 == 0 else 0


def a_q(f: Poly, p: int, n: int) -> int:
    """Trace of Frobenius over F_{p^n}, by counting: #C(F_q) = q + 1 - a_q, with
    #C(F_q) = q + sum_x chi_q(f(x)) + 1 + excess at infinity."""
    return -char_sum(f, p, n) - points_at_infinity_excess(f, p, n)


def a_p(f: Poly, p: int) -> int:
    return a_q(f, p, 1)


def frobenius_angle(f: Poly, p: int) -> float:
    """alpha = sqrt(p) e^{i theta}: the normalised eigenvalue on the unit circle (plotting only)."""
    return acos(max(-1.0, min(1.0, a_p(f, p) / (2 * sqrt(p)))))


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

    @property
    def band(self) -> int:
        """Approximate row span in the banded layout: 2J columns per t, t over about Mm."""
        return 2 * self.J * self.M * self.m

    @property
    def frontal_bytes(self) -> int:
        """Estimated stored pivot rows of the frontal kernel (int8): conditions x band.
        Measured: 276 M at q = 2187 (estimate 274 M), 4.61 G at q = 6561 (4.50 G)."""
        return self.conditions * self.band

    @property
    def frontal_work(self) -> int:
        """Estimated elimination work, conditions x band^2 (9.4e13 took 40 min at q = 6561)."""
        return self.conditions * self.band ** 2


def least_J(q: int, m: int, A: int, M: int) -> int | None:
    """Smallest J with 2JA > M(J + A - 1) + (m-1)M(M-1)/2 (unknowns > conditions).
    The bound grows with J, so this J is optimal for the given M."""
    den = 2 * A - M
    if den <= 0:
        return None
    num = M * (A - 1) + (m - 1) * M * (M - 1) // 2
    return max(1, num // den + 1)


def params_for(p: int, m: int, n: int, M: int, A: int | None = None) -> Params | None:
    q = p ** n
    A = (q - m) // 2 if A is None else A  # Stepanov's non-vanishing range: 2(A-1) + m < q
    J = least_J(q, m, A, M) if A > 0 and 1 <= M <= min(q - 1, (q - 1) // 2) else None
    return Params(p, n, m, J, A, M) if J else None


def choose_params(p: int, m: int, n: int = 1) -> Params | None:
    """Minimise the a-priori bound over M (J = least_J); None if infeasible.
    Exhaustive for small q; for large q a grid around M ~ sqrt(q), refined locally.
    Any feasible choice is sound: only the size of the bound depends on the search."""
    q = p ** n
    top = min(q - 1, (q - 1) // 2)
    if top <= 20000:
        Ms = range(1, top + 1)
    else:
        hi = min(top, 8 * isqrt(q) + 10)
        Ms = sorted({max(1, hi * i // 4000) for i in range(1, 4001)})

    def best(Ms):
        return min((P for P in (params_for(p, m, n, M) for M in Ms) if P),
                   key=lambda P: (P.bound, P.unknowns), default=None)

    P = best(Ms)
    return best(range(max(1, P.M - 2000), min(top, P.M + 2000) + 1)) if P and top > 20000 else P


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
        """R != 0 and (x - a)^M | R for every a in S_eps. The (x - a) are coprime, so this
        is V^M | R with V = level_polynomial, checked exactly in F_p[x]; and deg V must
        equal |S_eps| as counted in F_q, so V has no root outside S_eps or missing."""
        P = self.params
        V = level_polynomial(f, P.p, self.eps, P.n)
        return bool(self.R) and deg(V) == self.size_S and not remainder(self.R, power(V, P.M, P.p), P.p)


def column(P: Params, kind: int, j: int, t: int) -> int:
    """Banded layout: unknown t-th coefficient of r_j (kind 0) or s_j (kind 1) at (2t + kind) J + j.
    Ordering by t first makes the condition matrix banded (see _kernel_frontal)."""
    return (2 * t + kind) * P.J + j


@dataclass(frozen=True, eq=False)
class ConditionRows:
    """The condition matrix in closed form, served band by band and never stored whole.

    Row (k, r) is the coefficient of x^r in sum_j x^j P_{k,j}, i.e. row offsets[k] + r.
    D^i x^t = binom(t, i) x^{t-i} is a monomial, so column (kind, j, t) meets block k
    only at degrees d = r - j with w = d - t + k in [0, km], with entry T[kind, k, t, w]:
        kind 0 (r_j): binom(t, k) f^k[w],
        kind 1 (s_j): eps sum_i binom(t, i) (f^i h_{k-i})[w - (k - i)],
    and d in [0, A - 1 + k(m - 1)]. Ordering columns by t (`column`) makes it banded."""
    P: Params
    T: np.ndarray          # (2, M, A, (M - 1) m + 1) templates mod p
    offsets: np.ndarray    # first row of each block k

    @classmethod
    def build(cls, f: Poly, P: Params, eps: int) -> "ConditionRows":
        p, c, A, M, m = P.p, P.c, P.A, P.M, P.m
        g = power(f, c, p)
        h = [divexact(hasse(g, k, p), power(f, c - k, p), p) for k in range(M)]
        fpow = [power(f, i, p) for i in range(M)]
        binom = [np.array([comb(t, i) % p for t in range(A)], dtype=np.int64) for i in range(M)]
        W = (M - 1) * m + 1

        def window(poly: Poly, lead: int) -> np.ndarray:
            w = np.zeros(W, dtype=np.int64)
            w[lead: lead + len(poly)] = poly
            return w

        T = np.zeros((2, M, A, W), dtype=small_dtype(p))
        for k in range(M):
            T[0, k] = binom[k][:, None] * window(fpow[k], 0)[None, :] % p
            T[1, k] = sum(binom[i][:, None] * window(mul(fpow[i], h[k - i], p), k - i)[None, :]
                          for i in range(k + 1)) * eps % p
        return cls(P, T, np.cumsum([0] + [P.rows(k) for k in range(M)]))

    @property
    def shape(self) -> tuple[int, int]:
        return int(self.offsets[-1]), self.P.unknowns

    def _decode(self, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        k = np.searchsorted(self.offsets, rows, side="right") - 1
        return k, rows - self.offsets[k]

    def spans(self) -> tuple[np.ndarray, np.ndarray]:
        """First and last column each row can touch (a superset of its support)."""
        P, J, A, m = self.P, self.P.J, self.P.A, self.P.m
        first, last = [], []
        for k in range(P.M):
            d = np.arange(P.rows(k))[:, None] - np.arange(J)[None, :]
            lo, hi = np.maximum(0, d + k - k * m), np.minimum(A - 1, d + k)
            ok = (d >= 0) & (d <= A - 1 + k * (m - 1)) & (lo <= hi)
            first.append(np.where(ok, 2 * lo * J + np.arange(J), P.unknowns).min(axis=1))
            last.append(np.where(ok, (2 * hi + 1) * J + np.arange(J), -1).max(axis=1))
        return np.concatenate(first), np.concatenate(last)

    def block(self, rows: np.ndarray, c0: int, c1: int, chunk: int = 256) -> np.ndarray:
        """Dense rows x [c0, c1), int64."""
        P, J = self.P, self.P.J
        cols = np.arange(c0, c1)
        t, kind, j = cols // (2 * J), cols // J % 2, cols % J
        W = self.T.shape[-1]
        out = np.zeros((len(rows), c1 - c0), dtype=np.int64)
        for lo in range(0, len(rows), chunk):
            k, r = self._decode(np.asarray(rows[lo: lo + chunk]))
            d = r[:, None] - j[None, :]
            w = d - t[None, :] + k[:, None]
            ok = (w >= 0) & (w < W) & (d >= 0) & (d <= (P.A - 1 + k * (P.m - 1))[:, None])
            out[lo: lo + chunk] = np.where(ok, self.T[kind[None, :], k[:, None], t[None, :], np.clip(w, 0, W - 1)], 0)
        return out

    def dense(self) -> np.ndarray:
        rows, cols = self.shape
        mat = np.zeros((rows, cols), dtype=small_dtype(self.P.p))
        for lo in range(0, rows, 1024):
            mat[lo: lo + 1024] = self.block(np.arange(lo, min(lo + 1024, rows)), 0, cols)
        return mat


def small_dtype(p: int):
    return np.int8 if p < 128 else np.int64


def condition_matrix(f: Poly, P: Params, eps: int) -> np.ndarray:
    """Rows: coefficients of P_0..P_{M-1} (block k has rows(k) rows); columns: `column`."""
    return ConditionRows.build(f, P, eps).dense()


@dataclass(frozen=True, eq=False)
class DenseRows:
    """A stored matrix behind the ConditionRows interface."""
    mat: np.ndarray

    @property
    def shape(self) -> tuple[int, int]:
        return self.mat.shape

    def spans(self) -> tuple[np.ndarray, np.ndarray]:
        return row_spans(self.mat)

    def block(self, rows: np.ndarray, c0: int, c1: int) -> np.ndarray:
        return self.mat[rows, c0:c1].astype(np.int64)


# --- kernels mod p -------------------------------------------------------------

CAPACITY = {"flint": 12_000, "numpy": 4_000, "frontal": 400_000}  # unknowns: memory/time, not soundness
FRONTAL_BUDGET = {"bytes": 6 * 10 ** 9, "work": 3 * 10 ** 14}  # about 10 GB peak, 2 h per certificate


def fits(P: Params) -> bool:
    return (P.unknowns <= certified_capacity() and P.frontal_bytes <= FRONTAL_BUDGET["bytes"]
            and P.frontal_work <= FRONTAL_BUDGET["work"])


@cache
def certified_params(p: int, m: int, n: int = 1) -> Params | None:
    """Parameters for the certified tier: `choose_params` when it fits the budget,
    else the best bound over (M, A) among those that fit, A below its maximum
    (Stepanov's range only needs 2(A-1) + m < q). None if nothing fits or the bound
    would be trivial. Any choice is sound: only the size of the bound depends on it."""
    P = choose_params(p, m, n)
    if P is None or fits(P):
        return P
    q = p ** n
    top, amax = min((q - 1) // 2, 8 * isqrt(q) + 10, 1000), (q - m) // 2  # the budget keeps M small

    def best(grid):
        return min((P for P in (params_for(p, m, n, M, A) for M, A in grid) if P and fits(P)),
                   key=lambda P: (P.bound, P.unknowns), default=None)

    step = max(1, amax // 400)
    P = best((M, A) for M in range(1, top + 1) for A in range(step, amax + 1, step))
    if P is not None:
        P = best((M, A) for M in range(max(1, P.M - 3), P.M + 4)
                 for A in range(max(1, P.A - step), min(amax, P.A + step) + 1))
    return P if P is not None and _trace_bound(q, m, P.bound) < q else None


def default_backend(unknowns: int = 0) -> str:
    if HAVE_FLINT and unknowns <= CAPACITY["flint"]:
        return "flint"
    return "numpy" if unknowns <= CAPACITY["numpy"] else "frontal"


def certified_capacity(backend: str | None = None) -> int:
    return CAPACITY[backend] if backend else max(CAPACITY.values())


def kernel(mat, p: int, backend: str | None = None, **opts) -> np.ndarray:
    """A basis of the kernel mod p, one vector per row. `mat` is an array or a
    ConditionRows; only the frontal backend works without storing it whole.
    All backends are exact; they may return different bases of the same space."""
    name = backend or default_backend(mat.shape[1])
    if name == "frontal":
        return _kernel_frontal(mat if isinstance(mat, ConditionRows) else DenseRows(np.asarray(mat)), p, **opts)
    dense = mat.dense() if isinstance(mat, ConditionRows) else np.asarray(mat)
    return {"flint": _kernel_flint, "numpy": _kernel_numpy}[name](dense, p)


def _to_flint(a: np.ndarray, p: int):
    return flint.nmod_mat(a.shape[0], a.shape[1], (a.astype(np.int64) % p).ravel().tolist(), p)


def _from_flint(a, rows: int, cols: int) -> np.ndarray:
    return np.array([int(x) for x in a.entries()], dtype=np.int64).reshape(rows, cols)


def _kernel_flint(mat: np.ndarray, p: int) -> np.ndarray:
    X, nullity = _to_flint(mat, p).nullspace()
    return _from_flint(X, mat.shape[1], mat.shape[1])[:, :nullity].T.copy()


def _rref_numpy(mat: np.ndarray, p: int) -> tuple[np.ndarray, list[int]]:
    """Reduced row echelon form mod p and its pivot columns."""
    a = mat.astype(np.int64) % p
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
    return a, pivots


def rref(mat: np.ndarray, p: int) -> tuple[np.ndarray, list[int]]:
    """(R, pivot columns) with R the reduced row echelon form mod p; FLINT when available."""
    rows, cols = mat.shape
    if not HAVE_FLINT or rows == 0 or cols == 0:
        return _rref_numpy(mat, p)
    R, rank = _to_flint(mat, p).rref()
    R = _from_flint(R, rows, cols)
    return R, [int(np.flatnonzero(R[i])[0]) for i in range(rank)]


def rref_row(mat: np.ndarray, p: int, i: int) -> np.ndarray:
    """Row i of the RREF mod p, converting only that row out of FLINT."""
    if not HAVE_FLINT:
        return _rref_numpy(mat, p)[0][i]
    R, _ = _to_flint(mat, p).rref()
    return np.array([int(R[i, j]) for j in range(mat.shape[1])], dtype=np.int64)


def inverse(G: np.ndarray, p: int) -> np.ndarray:
    n = G.shape[0]
    if HAVE_FLINT:
        return _from_flint(_to_flint(G, p).inv(), n, n)
    R, piv = _rref_numpy(np.hstack([G, np.eye(n, dtype=np.int64)]), p)
    assert piv == list(range(n)), "singular"
    return R[:, n:]


def _matmul(a: np.ndarray, b: np.ndarray, p: int, budget: int = 1 << 24) -> np.ndarray:
    """Exact a @ b mod p through float BLAS, in tiles of at most `budget` entries: every
    partial sum is an integer below inner * (p - 1)^2, exact in float32 under 2^24 and
    in float64 under 2^53."""
    inner = a.shape[1]
    exact = inner * (p - 1) ** 2
    assert exact < 2 ** 53
    dt = np.float32 if exact < 2 ** 24 else np.float64
    out = np.empty((a.shape[0], b.shape[1]), dtype=np.int64)
    cstep = max(1, budget // max(inner, 1))
    rstep = max(1, budget // max(min(cstep, b.shape[1]), inner, 1))
    for c in range(0, b.shape[1], cstep):
        bf = b[:, c: c + cstep].astype(dt)
        for r in range(0, a.shape[0], rstep):
            out[r: r + rstep, c: c + cstep] = (a[r: r + rstep].astype(dt) @ bf).astype(np.int64) % p
    return out


def _kernel_numpy(mat: np.ndarray, p: int) -> np.ndarray:
    a, pivots = _rref_numpy(mat, p)
    free = np.setdiff1d(np.arange(a.shape[1]), pivots)
    V = np.zeros((len(free), a.shape[1]), dtype=np.int64)
    V[np.arange(len(free)), free] = 1
    V[:, pivots] = (-a[: len(pivots), free].T) % p
    return V


def row_spans(mat: np.ndarray, chunk: int = 2048) -> tuple[np.ndarray, np.ndarray]:
    """First and last nonzero column of every row (-1 for a zero row)."""
    first, last = np.full(mat.shape[0], -1), np.full(mat.shape[0], -1)
    for lo in range(0, mat.shape[0], chunk):
        nz = mat[lo: lo + chunk] != 0
        has = nz.any(axis=1)
        first[lo: lo + chunk] = np.where(has, nz.argmax(axis=1), -1)
        last[lo: lo + chunk] = np.where(has, mat.shape[1] - 1 - nz[:, ::-1].argmax(axis=1), -1)
    return first, last


def _kernel_frontal(rows_src, p: int, block: int = 512, stats: dict | None = None) -> np.ndarray:
    """Frontal elimination for a banded matrix, exact mod p, fetching rows on demand.

    Columns are taken in chunks [c0, c0 + block). Every row whose span starts in the
    chunk is fetched (`rows_src.block`) into the dense front F, so the chunk's columns
    are fully summed: no row outside F touches them. In the chunk's leading block L,
    independent rows P and columns C with L[P][:, C] invertible are found, the other
    rows are cleared by one rank-|P| update (float BLAS, exact), and the rows P are
    stored. Row operations preserve the kernel, so this is correct for any matrix and
    any superset of the true spans; the band only makes it fast. Kernel vectors are
    the free columns set to 1, back-substituted through the stored blocks in reverse."""
    rows, cols = rows_src.shape
    store = small_dtype(p)
    first, last = rows_src.spans()
    live = (first >= 0) & (last >= first)
    order = np.flatnonzero(live)[np.argsort(first[live], kind="stable")]
    blocks: list[tuple[int, np.ndarray, np.ndarray, np.ndarray]] = []
    pivot = np.zeros(cols, dtype=bool)
    F, c0, ptr = np.zeros((0, 0), dtype=store), 0, 0
    peak = 0
    while c0 < cols:
        lead = min(c0 + block, cols)
        stop = ptr + int(np.searchsorted(first[order[ptr:]], lead))
        new, ptr = order[ptr:stop], stop
        end = max(c0 + F.shape[1], lead, int(last[new].max()) + 1 if len(new) else 0)
        G = np.zeros((F.shape[0] + len(new), end - c0), dtype=store)
        G[: F.shape[0], : F.shape[1]] = F
        if len(new):
            G[F.shape[0]:] = rows_src.block(new, c0, end)
        F, b = G, lead - c0
        peak = max(peak, F.size)
        L = F[:, :b]
        _, prow = rref(L.T, p) if F.shape[0] else (None, [])   # independent rows of L
        others = np.setdiff1d(np.arange(F.shape[0]), prow)
        rest = F[others, b:]
        if prow:
            Lp = L[prow]
            _, C = rref(Lp, p)                                 # columns making Lp[:, C] invertible
            C = np.array(C)
            Ginv = inverse(Lp[:, C], p)
            X = _matmul(L[others][:, C], Ginv, p)              # L[others] = X L[prow]
            for r in range(0, len(others), 2048):
                rest[r: r + 2048] = (rest[r: r + 2048] - _matmul(X[r: r + 2048], F[prow, b:], p)) % p
            blocks.append((c0, F[prow], C, Ginv.astype(store)))
            pivot[c0 + C] = True
        F = rest[rest.any(axis=1)]
        c0 = lead
    free = np.flatnonzero(~pivot)
    V = np.zeros((cols, len(free)), dtype=store)              # all kernel vectors at once
    V[free, np.arange(len(free))] = 1
    for c0, Fp, C, Ginv in reversed(blocks):
        seg = V[c0: c0 + Fp.shape[1]].astype(np.int64)
        seg[C] = 0
        V[c0 + C] = (-_matmul(Ginv, _matmul(Fp, seg, p), p)) % p
    if stats is not None:
        stats.update(peak_front=peak, stored=sum(Fp.size for _, Fp, _, _ in blocks), nullity=len(free))
    return V.T


def assemble(f: Poly, P: Params, v: np.ndarray) -> Poly:
    p, J, A = P.p, P.J, P.A
    g = power(f, P.c, p)
    r = [norm(v[[column(P, 0, j, t) for t in range(A)]].tolist(), p) for j in range(J)]
    s = [norm(v[[column(P, 1, j, t) for t in range(A)]].tolist(), p) for j in range(J)]
    return reduce(lambda acc, j: add(acc, shift(add(r[j], mul(s[j], g, p), p), P.q * j), p), range(J), ())


def least_degree(basis: np.ndarray, P: Params) -> np.ndarray:
    """The kernel vector whose highest-degree unknown is lowest: unknown (kind, j, t)
    contributes x^{qj + t + kind cm} to R, so echelonize with columns by degree
    descending and take the last row; only a window of the highest-degree columns is
    echelonized, together with I to record the combination. deg R is at most that degree, and the choice is
    canonical (independent of the backend's basis)."""
    if len(basis) == 0:
        raise ArithmeticError("trivial kernel")
    J, A = P.J, P.A
    weight = np.empty(P.unknowns, dtype=np.int64)
    for kind in (0, 1):
        for j in range(J):
            weight[[column(P, kind, j, t) for t in range(A)]] = P.q * j + np.arange(A) + kind * P.c * P.m
    order = np.argsort(-weight, kind="stable")
    K, width = len(basis), 2 * len(basis)
    while True:  # [H | I] in RREF: last row = x H with x the transform, zero left of its pivot
        width = min(width, P.unknowns)
        row = rref_row(np.hstack([basis[:, order[:width]], np.eye(K, dtype=np.int64)]), P.p, K - 1)
        if np.flatnonzero(row)[0] < width or width == P.unknowns:
            return _matmul(row[None, width:], basis, P.p)[0]
        width *= 2


@cache
def stepanov(f: Poly, p: int, eps: int, n: int = 1, params: Params | None = None,
             backend: str | None = None) -> Certificate:
    P = params or choose_params(p, deg(f), n)
    if P is None:
        raise ValueError(f"no feasible Stepanov parameters for q = {p}^{n}")
    basis = kernel(ConditionRows.build(f, P, eps), p, backend)
    R = assemble(f, P, least_degree(basis, P))
    cert = Certificate(P, eps, R, len(level_set(f, p, eps, n)))
    if not cert.verify(f):
        raise AssertionError(f"Stepanov certificate failed verification for q = {p}^{n}, eps = {eps}")
    return cert


# --- zeta of the curve: Weil polynomials ------------------------------------
#
# L(T) = 1 + c_1 T + ... + c_{2g} T^{2g} = prod (1 - alpha_i T), with the
# functional equation c_{g+k} = p^k c_{g-k} (an input: rationality of zeta),
# and a_{p^n} = s_n = sum alpha_i^n (Newton). A coefficient vector is written
# by its free half c = (c_1, ..., c_g).

def genus(f: Poly) -> int:
    """deg f = 2g + 1 (one point at infinity) or 2g + 2 (1 + chi_q(lc) of them)."""
    m = deg(f)
    if m < 3:
        raise ValueError("deg f >= 3 needed for genus >= 1")
    return (m - 1) // 2


def complete(c: tuple[int, ...], p: int) -> tuple[int, ...]:
    """(1, c_1, ..., c_{2g}) from the free half, by the functional equation."""
    g, full = len(c), (1,) + tuple(c)
    return full + tuple(p ** k * full[g - k] for k in range(1, g + 1))


def iter_power_sums(c: tuple[int, ...], p: int):
    """s_1, s_2, ... of the roots, by Newton: s_n = -sum_{i<n} c_i s_{n-i} - n c_n."""
    full = complete(c, p)
    two_g = len(full) - 1
    s: list[int] = []
    for n in count(1):
        tail = sum(full[i] * s[n - i - 1] for i in range(1, min(n - 1, two_g) + 1))
        s.append(-tail - (n * full[n] if n <= two_g else 0))
        yield s[-1]


def power_sums(c: tuple[int, ...], p: int, top: int) -> tuple[int, ...]:
    return tuple(islice(iter_power_sums(c, p), top))


def l_polynomial(f: Poly, p: int) -> tuple[int, ...]:
    """The true free half (c_1..c_g), from point counts over F_{p^n}, n <= g."""
    g = genus(f)
    s = [a_q(f, p, n) for n in range(1, g + 1)]
    c: list[int] = []
    for k in range(1, g + 1):
        num = s[k - 1] + sum(c[i - 1] * s[k - i - 1] for i in range(1, k))
        assert num % k == 0
        c.append(-num // k)
    return tuple(c)


def weil_box(p: int, bounds: dict[int, int], g: int):
    """Every integer free half c with |s_n(c)| <= U_n for n = 1..g (Newton, exact)."""
    def extend(c: tuple[int, ...]):
        k = len(c) + 1
        if k > g:
            yield c
            return
        s = power_sums(c + (0,) * (g - len(c)), p, k - 1)  # s_1..s_{k-1} depend on c_1..c_{k-1} only
        T = sum(c[i - 1] * s[k - i - 1] for i in range(1, k))
        U = bounds[k]
        for ck in range(-((U + T) // k), (U - T) // k + 1):  # |-k c_k - T| <= U
            yield from extend(c + (ck,))
    yield from extend(())


# --- exact RH test: all roots of P on |x| = sqrt p ----------------------------

QPoly = tuple[Fraction, ...]  # rational coefficients, low -> high, trimmed


def q_norm(a) -> QPoly:
    a = [Fraction(x) for x in a]
    while a and a[-1] == 0:
        a.pop()
    return tuple(a)


def q_sub(a: QPoly, b: QPoly) -> QPoly:
    n = max(len(a), len(b))
    return q_norm((a[i] if i < len(a) else 0) - (b[i] if i < len(b) else 0) for i in range(n))


def q_divmod(a: QPoly, b: QPoly) -> tuple[QPoly, QPoly]:
    rem, quo = list(a), [Fraction(0)] * max(len(a) - len(b) + 1, 0)
    for i in reversed(range(len(quo))):
        t = rem[i + len(b) - 1] / b[-1]
        quo[i] = t
        for j, bj in enumerate(b):
            rem[i + j] -= t * bj
    return q_norm(quo), q_norm(rem)


def q_gcd(a: QPoly, b: QPoly) -> QPoly:
    while b:
        a, b = b, q_divmod(a, b)[1]
    return q_norm(x / a[-1] for x in a)


def q_deriv(a: QPoly) -> QPoly:
    return q_norm(k * a[k] for k in range(1, len(a)))


def real_weil_polynomial(c: tuple[int, ...], p: int) -> QPoly:
    """h with P(x) = x^g h(x + p/x): h = c_g + sum_k c_{g-k} D_k, where
    D_k(x + p/x) = x^k + (p/x)^k, i.e. D_0 = 2, D_1 = t, D_k = t D_{k-1} - p D_{k-2}."""
    g, full = len(c), (1,) + tuple(c)
    D = reduce(lambda acc, _: acc + [q_sub((0,) + acc[-1], tuple(p * x for x in acc[-2]))],
               range(g - 1), [q_norm((2,)), q_norm((0, 1))])
    terms = [tuple(full[g - k] * x for x in D[k]) for k in range(1, g + 1)] + [(full[g],)]
    return reduce(lambda acc, t: q_sub(acc, tuple(-x for x in t)), terms, ())


def sign_at_2sqrtp(a: QPoly, p: int, side: int) -> int:
    """Exact sign of a(side * 2 sqrt p) = A + B sqrt p, A, B rational."""
    A = sum(x * (2 * side) ** k * p ** (k // 2) for k, x in enumerate(a) if k % 2 == 0)
    B = sum(x * (2 * side) ** k * p ** (k // 2) for k, x in enumerate(a) if k % 2 == 1)
    sa, sb = (A > 0) - (A < 0), (B > 0) - (B < 0)
    if sa == sb or sb == 0:
        return sa
    if sa == 0:
        return sb
    return sa if A * A > B * B * p else (sb if A * A < B * B * p else 0)


def is_weil(c: tuple[int, ...], p: int) -> bool:
    """All roots of P on |x| = sqrt p  iff  all roots of h real and in [-2 sqrt p, 2 sqrt p].
    Exact: squarefree part, boundary factor t^2 - 4p removed, then a Sturm count."""
    h = real_weil_polynomial(c, p)
    sqf = q_divmod(h, q_gcd(h, q_deriv(h)))[0] if len(h) > 2 else h
    boundary = q_norm((-4 * p, 0, 1))
    quo, rem = q_divmod(sqf, boundary)
    sqf = quo if not rem else sqf  # t^2 - 4p irreducible: both endpoints are roots or neither
    if len(sqf) <= 1:
        return True
    seq = [sqf, q_deriv(sqf)]
    while len(seq[-1]) > 1:
        r = q_divmod(seq[-2], seq[-1])[1]
        if not r:
            break
        seq.append(tuple(-x for x in r))

    def changes(side: int) -> int:
        signs = [s for s in (sign_at_2sqrtp(q, p, side) for q in seq) if s]
        return sum(a != b for a, b in zip(signs, signs[1:]))

    return changes(-1) - changes(1) == len(sqf) - 1


# --- amplification -----------------------------------------------------------

def _trace_bound(q: int, m: int, B: int) -> int:
    """|sum chi| = | |S_+| - |S_-| | <= 2B - (q - z) <= 2B - q + m, from |S_+-| <= B and
    |S_+| + |S_-| = q - z with z <= m; capped by the trivial q. Even m adds the
    point-at-infinity term: |a_q| <= |sum chi| + 1."""
    return min(q, 2 * B - q + m) + (1 - m % 2)


def a_q_bound(f: Poly, p: int, n: int = 1) -> int:
    """Certified tier: U_n from computed, self-verified certificates (B = deg R // M).
    Past the budget (`certified_params` is None) it returns the trivial bound: sound, never a guess."""
    q, m = p ** n, deg(f)
    P = certified_params(p, m, n)
    if P is None:
        return _trace_bound(q, m, q)
    return _trace_bound(q, m, max(stepanov(f, p, e, n, params=P).bound for e in (1, -1)))


def a_q_bound_theorem(f: Poly, p: int, n: int = 1) -> int:
    """Theorem tier: U_n from the parameter count alone (B = deg_bound // M).
    Sound given Stepanov's non-vanishing lemma (README), which needs f squarefree
    and 2(A-1) + m < q; the certified tier spot-checks it."""
    q, m = p ** n, deg(f)
    P = choose_params(p, m, n)
    return q if P is None else _trace_bound(q, m, P.bound)


@dataclass(frozen=True)
class Amplification:
    p: int
    g: int
    bounds: dict[int, int]                    # n -> U_n
    box_size: int                             # integer free halves with |s_n| <= U_n, n <= g
    candidates: tuple[tuple[int, ...], ...]   # those in the box violating RH
    witnesses: dict[tuple[int, ...], int]     # excluded c -> n with |s_n(c)| > U_n

    @property
    def survivors(self) -> tuple[tuple[int, ...], ...]:
        return tuple(c for c in self.candidates if c not in self.witnesses)

    @property
    def conclusive(self) -> bool:
        """True iff every RH-violating candidate is excluded: all |alpha_i| = sqrt p."""
        return not self.survivors

    def radius_bound(self, n: int) -> float:
        """Display only, genus 1: |alpha| / sqrt(p) <= this, from |alpha|^n - (p/|alpha|)^n <= U_n."""
        U, pn = self.bounds[n], self.p ** n
        return ((U + sqrt(U * U + 4 * pn)) / 2) ** (1 / n) / sqrt(self.p)


def amplify(f: Poly, p: int, top: int, bound=a_q_bound) -> Amplification:
    """Exclude every RH-violating integer L-polynomial allowed by U_1..U_g, using
    |s_n| > U_n for some n <= top. `bound` is a_q_bound (certified) or
    a_q_bound_theorem (parameter count + Stepanov's lemma)."""
    if not squarefree(f, p):
        raise ValueError(f"f is not squarefree mod {p}")
    g = genus(f)
    U = cache(lambda n: bound(f, p, n))  # lazy: large n only for late survivors

    def witness(c):
        return next((n for n, s in zip(range(1, top + 1), iter_power_sums(c, p)) if abs(s) > U(n)), None)

    box = tuple(weil_box(p, {n: U(n) for n in range(1, g + 1)}, g))
    candidates = tuple(c for c in box if not is_weil(c, p))
    witnesses = {c: n for c in candidates for n in (witness(c),) if n is not None}
    used = max([g, *witnesses.values()] + ([top] if len(witnesses) < len(candidates) else []))
    return Amplification(p, g, {n: U(n) for n in range(1, used + 1)}, len(box), candidates, witnesses)
