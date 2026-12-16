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


def remainder(a: Poly, b: Poly, p: int) -> Poly:
    rem, inv = list(a), pow(b[-1], -1, p)
    for i in reversed(range(len(a) - len(b) + 1)):
        t = rem[i + len(b) - 1] * inv % p
        for j, bj in enumerate(b):
            rem[i + j] = (rem[i + j] - t * bj) % p
    return norm(rem, p)


def squarefree(f: Poly, p: int) -> bool:
    """gcd(f, f') = 1 over F_p (so y^2 = f(x) is smooth in the affine plane)."""
    a, b = f, hasse(f, 1, p)
    while b:
        a, b = b, remainder(a, b, p)
    return deg(a) == 0


def evaluate(a: Poly, x: int, p: int) -> int:
    return reduce(lambda acc, coef: (acc * x + coef) % p, reversed(a), 0)


# --- F_q, q = p^n -----------------------------------------------------------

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
            if tail[0] == 0:
                continue
            powers = [one]
            for _ in range(q - 2):
                powers.append(times_t(powers[-1], tail))
            idx = np.array([int(np.dot(d, weights)) for d in powers])
            if len(set(idx.tolist())) == q - 1 and times_t(powers[-1], tail) == one:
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


def least_J(q: int, m: int, A: int, M: int) -> int | None:
    """Smallest J with 2JA > M(J + A - 1) + (m-1)M(M-1)/2 (unknowns > conditions).
    The bound grows with J, so this J is optimal for the given M."""
    den = 2 * A - M
    if den <= 0:
        return None
    num = M * (A - 1) + (m - 1) * M * (M - 1) // 2
    return max(1, num // den + 1)


def params_for(p: int, m: int, n: int, M: int) -> Params | None:
    q = p ** n
    A = (q - m) // 2  # Stepanov's non-vanishing range: 2(A-1) + m < q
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


CAPACITY = {"flint": 12_000, "numpy": 4_000}  # unknowns: dense memory and time, not soundness


def default_backend() -> str:
    return "flint" if HAVE_FLINT else "numpy"


def certified_capacity(backend: str | None = None) -> int:
    return CAPACITY[backend or default_backend()]


def kernel(mat: np.ndarray, p: int, backend: str | None = None):
    """Yield a basis of the kernel mod p. Both backends are exact; they may return
    different bases of the same space."""
    return {"flint": _kernel_flint, "numpy": _kernel_numpy}[backend or default_backend()](mat, p)


def _kernel_flint(mat: np.ndarray, p: int):
    rows, cols = mat.shape
    X, nullity = flint.nmod_mat(rows, cols, (mat % p).ravel().tolist(), p).nullspace()
    for j in range(nullity):
        yield np.array([int(X[i, j]) for i in range(cols)], dtype=np.int64)


def _kernel_numpy(mat: np.ndarray, p: int):
    """Reduced row echelon form; one kernel vector per free column."""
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
def stepanov(f: Poly, p: int, eps: int, n: int = 1, params: Params | None = None,
             backend: str | None = None) -> Certificate:
    P = params or choose_params(p, deg(f), n)
    if P is None:
        raise ValueError(f"no feasible Stepanov parameters for q = {p}^{n}")
    R = next(R for R in (assemble(f, P, v) for v in kernel(condition_matrix(f, P, eps), p, backend)) if R)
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
    Past the backend's capacity it returns the trivial bound: sound, never a guess."""
    q, m = p ** n, deg(f)
    P = choose_params(p, m, n)
    if P is None or P.unknowns > certified_capacity():
        return _trace_bound(q, m, q)
    return _trace_bound(q, m, max(stepanov(f, p, e, n).bound for e in (1, -1)))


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
