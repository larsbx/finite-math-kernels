# Stepanov toy: RH for y² = f(x) over 𝔽_q, with amplification

This is the finite-field skeleton of the auxiliary-polynomial route to RH.
Lattice and Hadamard-covolume arguments of the Alpöge–Claude kind are
reported to be modelled on it.

```
cd experiments/stepanov_toy
python3 -m unittest -v     # 21 tests, about 5 s
python3 report.py          # figure.svg + results.md, about 3 min
```

Dependencies: Python ≥ 3.10 and numpy. The SVG is written by hand.

Status: an exploratory experiment, outside the kernel and not wired into
`pixi run test`. It promotes no claim. All arithmetic deciding the
certificates is exact: linear algebra mod p, 𝔽_q table arithmetic and
integer recurrences. Floats appear only in `frobenius_angle` and
`Amplification.radius_bound`, which are used for display.

## The statement

Let E : y² = f(x), with deg f = 3, and #E(𝔽_p) = p + 1 − a_p. The Frobenius
eigenvalues α, ᾱ satisfy α + ᾱ = a_p and αᾱ = p.
"RH for E" is the statement |α| = √p, which is equivalent to |a_p| ≤ 2√p.

| circle/tensor picture for ζ | here |
|---|---|
| w_ρ = 1 − 1/ρ on the unit circle | α/√p on the unit circle (figure, left) |
| functional equation: inversion w ↦ 1/w̄ | αᾱ = p: α/√p ↦ √p/ᾱ = α/√p |
| Li: \|w\| > 1 ⇒ \|w\|ⁿ blows up | amplification: a bound on α^n + ᾱ^n for every n forces \|α\| ≤ √p |
| "no zeros inside, then reflect" | Stepanov bound for \|S_±\|, then αᾱ = p |

The test `test_traces_over_extensions_follow_the_zeta_recurrence` checks
the input αᾱ = p and a_{pⁿ} = αⁿ + ᾱⁿ. It counts points over 𝔽_{pⁿ} by
brute force and compares the result with sₙ = a_p sₙ₋₁ − p sₙ₋₂.

## Stepanov's method (`stepanov.py`)

Write q = pⁿ. Let c = (q−1)/2 and g = f^c, so that g(x) = χ_q(f(x)) for
x ∈ 𝔽_q. Define S_ε = {x ∈ 𝔽_q : g(x) = ε}. Below, the case n = 1 is
written with p; for general n, replace p by q in x^{pj}, A, c and the
degree bound.

Look for

$$R(x) = \sum_{j<J} \big(r_j(x) + s_j(x)\,g(x)\big)\,x^{pj},\qquad \deg r_j, s_j < A = \lfloor (p-m)/2 \rfloor .$$

Two facts make this work:

1. For 0 < k < p the Hasse derivative D^k kills x^{pj}. On S_ε we have
   x^p = x and f^c = ε. Writing D^n(f^c) = f^{c−n} h_n, this gives
   f(a)^k (D^k R)(a) = P_k(a), where P_k is an explicit polynomial in the
   r_j and s_j. Requiring P_k ≡ 0 for all k < M is a linear system.
   **The number of equations does not depend on S_ε.**
2. If there are more unknowns (2JA) than conditions, Σ_k (J + A − 1 + k(m−1)),
   then a nonzero R exists. It vanishes to order ≥ M at every point of S_ε, so

$$M\,|S_\varepsilon| \le \deg R \le p(J-1) + A - 1 + cm .$$

The leading terms of "unknowns − conditions" cancel. The lower-order terms
force J ≈ M/2 + O(M²/p), and optimising M ≍ √p gives
|S_ε| ≤ p/2 + O(√p). The ½ shows up as a square root, as with m ≍ √x in the
Lean proof's Theorem 1.2.

From |S_+| + |S_−| = p − z, where z is the number of roots of f, we get
|a_p| = ||S_−| − |S_+|| ≤ 2B − (p − z).

### Extension fields

f has coefficients in 𝔽_p, so the vanishing conditions do too. The linear
system is still solved mod p, and an 𝔽_p solution is also an 𝔽_q solution.
𝔽_q itself (the `GF` class, built from exp/log tables of a primitive
element) is needed only to find S_ε and to check that R vanishes there.

## What the code proves, per instance

For each q = pⁿ, `stepanov()` does the following:

- builds the condition matrix;
- finds a kernel vector mod p by Gaussian elimination;
- assembles R;
- runs `Certificate.verify`, which checks R ≠ 0 and D^k R(a) = 0 in 𝔽_q
  for every a ∈ S_ε and every k < M, and raises if either fails.

The certified bound is ⌊deg R / M⌋.

| | constant in \|S_ε\| ≤ p/2 + C√p |
|---|---|
| truth (Hasse–Weil) | C ≤ ~1 |
| a-priori parameter bound (`choose_params`) | C ≈ 2.3–2.8 |
| certified, using the actual deg R | C ≈ 0.9–1.0 for most p, ≈ 1.9 for some |

The certified constant often beats the a-priori one because the kernel
vector the solver returns happens to have a lower-degree R. That is luck
in the particular instance, not something the theorem guarantees. See
`results.md`.

## Amplification (`amplify`)

Let Uₙ = min(q, 2B − q + m) ≥ |a_{pⁿ}|. It comes from the Stepanov bounds
over 𝔽_{pⁿ} alone; no points are counted. The roots α, β of x² − a_p x + p
are real exactly when a_p² > 4p, and then |α| > √p. So:

1. List the candidates a ∈ ℤ with a² > 4p and |a| ≤ U₁.
2. For each candidate, run sₙ = a sₙ₋₁ − p sₙ₋₂ with s₀ = 2, s₁ = a. If
   a = a_p, then sₙ = a_{pⁿ}, so |sₙ| > Uₙ for any n rules a out.
3. If every candidate is ruled out, a_p² < 4p (equality is impossible for
   p prime). The roots are complex conjugates with αᾱ = p, so |α| = √p.

All three steps are integer arithmetic. For real roots, sₙ grows like |α|ⁿ
while Uₙ ≈ C√q = C p^{n/2}, so the constant C disappears under the n-th
root. `radius_bound(n)` shows this as ρₙ, a display-only float bounding
|α|/√p, which falls towards 1 as n grows.

Results for y² = x³ + x + 1 (from `results.md`):

| p | candidates | excluded at | conclusive |
|---|---|---|---|
| 3 | none, since U₁ = 3 < √12 | — | yes, trivially |
| 5 | ±5 | n = 3 (q = 125) | yes |
| 7 | ±6, ±7 | n = 3 (q = 343) | yes |
| 11, 13, 17 | 6–8 traces | n = 2 | yes |

Each of these rows is a certificate of |α| = √p that does not count points
over 𝔽_p.

## Inputs and limits

- **Input, not proved here.** That the zeta function is rational, i.e.
  αβ = p and a_{pⁿ} = αⁿ + βⁿ. The tests confirm it by counting for the
  primes and degrees used, but `amplify` assumes it.
- **Size.** Dense Gaussian elimination keeps q ≲ 400. Each prime needs
  only a few extensions, but making C^{1/n} itself close to 1 needs much
  larger n.
- **Higher genus** (deg f ≥ 5). The code accepts any squarefree f, but
  `a_q`, `amplify` and `frobenius_angle` assume an elliptic curve.
