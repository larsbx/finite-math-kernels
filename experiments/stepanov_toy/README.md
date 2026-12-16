# Stepanov toy: RH for y² = f(x) over 𝔽_q, any genus, with amplification

This is the finite-field skeleton of the auxiliary-polynomial route to RH.
Lattice and Hadamard-covolume arguments of the Alpöge–Claude kind are
reported to be modelled on it.

```
cd experiments/stepanov_toy
python3 -m unittest -v     # 44 tests: ~25 s with FLINT, ~50 s without (2 skipped)
python3 report.py          # figure.svg + results.md, about 4 min
```

Dependencies: Python ≥ 3.10 and numpy. Optional: `python-flint`
(`pip install python-flint`) for the certified tier's kernel mod p. The
SVG is written by hand.

Status: an exploratory experiment, outside the kernel and not wired into
`pixi run test`. It promotes no claim. All arithmetic deciding the
certificates is exact: linear algebra mod p, 𝔽_q table arithmetic and
integer recurrences, plus Sturm sequences over ℚ with signs decided exactly
in ℚ(√p). Floats appear only in `frobenius_angle` and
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

This section is the genus-1 case. For genus ≥ 2, see "Higher genus" below.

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

## Higher genus

Take C : y² = f(x) with f squarefree of degree m = 2g + 1 or 2g + 2.
Stepanov's construction is unchanged; only m enters the constants.

**Points at infinity.** The smooth model has 1 point at infinity for odd m,
and 1 + χ_q(lc) points (2 or 0) for even m, where lc is the leading
coefficient. So

$$a_q = -\sum_{x\in\mathbb F_q} \chi_q(f(x)) - [m \text{ even}]\,\chi_q(\mathrm{lc}),\qquad \chi_q(\mathrm{lc}) = \chi_p(\mathrm{lc})^n ,$$

because (q − 1)/(p − 1) = 1 + p + … + p^{n−1} ≡ n (mod 2). The trace bound
gains +1 for this term. Stepanov's lemma never used the parity of m.

Even-degree tests (`EvenDegree`):
- The substitution x = 1/u, y = v/u² turns x³ + x + c into
  c·u⁴ + u³ + u. That is the same curve, so a_q must agree for every n,
  including non-square c, where χ_q(c) alternates with n.
- Point counts for a sextic with a non-square leading coefficient satisfy
  rationality beyond n = g.
- Deleting the infinity term makes both of these tests fail; this was
  checked by hand.

**Zeta.** L(T) = 1 + c₁T + … + c_{2g}T^{2g} = ∏(1 − αᵢT), with the
functional equation c_{g+k} = p^k c_{g−k}, and a_{pⁿ} = sₙ = Σαᵢⁿ. Newton's
identities link the free half (c₁…c_g) to s₁…s_g, and give every sₙ by
recurrence (`power_sums`). `l_polynomial` recovers the true L from counts
over 𝔽_{pⁿ} for n ≤ g; the tests check that it predicts the counts for n > g.

**Exact RH test (`is_weil`).** Write P(x) = x^{2g}L(1/x) = x^g h(x + p/x),
where h = c_g + Σ_k c_{g−k} D_k and D_k(x + p/x) = x^k + (p/x)^k
(D₀ = 2, D₁ = t, D_k = tD_{k−1} − pD_{k−2}). Then every |αᵢ| = √p exactly
when every root of h is real and lies in [−2√p, 2√p]. The test:

- takes the squarefree part of h;
- removes the factor t² − 4p if it divides. It is irreducible, so either
  both endpoints are roots or neither is;
- counts the distinct real roots in (−2√p, 2√p) with a Sturm sequence,
  deciding each sign at ±2√p exactly as the sign of A + B√p with A, B ∈ ℚ.

**Amplification.** `weil_box` lists every integer free half whose power
sums obey |sₙ| ≤ Uₙ for n ≤ g; the true L is in it. The candidates are the
members of the box that fail `is_weil`. Each candidate is ruled out by the
first n with |sₙ| > Uₙ. If none survive, the true L satisfies RH.

### Two tiers for Uₙ

| tier | `bound=` | Uₙ from | assumes |
|---|---|---|---|
| certified | `a_q_bound` | computed R, `Certificate.verify` passed | nothing beyond the derivation; but q ≲ 1000 with FLINT, ≲ 400 without |
| theorem | `a_q_bound_theorem` | parameter count: ⌊deg_bound / M⌋ | Stepanov's lemma (below); any n, integer arithmetic |

**Stepanov's lemma.** Let f be squarefree and non-constant, with
2(A − 1) + m < q. If Σⱼ (rⱼ + sⱼg) x^{qj} = 0 with deg rⱼ, deg sⱼ < A, then
every rⱼ and sⱼ is 0. So any nonzero kernel vector gives R ≠ 0, and the
parameter count alone bounds |S_ε|.

*Proof.* Put R₁ = Σrⱼx^{qj} and R₂ = Σsⱼx^{qj}, so that R₁ = −gR₂.
Multiplying by f and squaring gives f·R₁² = f^{q+1}·R₂². Since
f ∈ 𝔽_p[x], f^q = f(x^q). Write ρ(x, Y) = ΣrⱼYʲ and σ(x, Y) = ΣsⱼYʲ.
Because 2(A − 1) + m < q, both sides are in canonical base-x^q form, so
f(x)·ρ² = f(Y)·σ² in 𝔽_p[x, Y]. An irreducible factor of the squarefree
f(x) appears to an odd power on the left and an even power on the right.
That is a contradiction unless ρ = σ = 0. ∎

The certified tier spot-checks the lemma: every computed R is nonzero and
verified. The fast `choose_params` takes, for each M, the least feasible J
in closed form (`least_J`). A test shows it matches the exhaustive search
on small cases.

### Results (theorem tier, from `results.md`)

| curve | g | p | RH-violating candidates | last witness n | conclusive |
|---|---|---|---|---|---|
| x³ + x + 1 | 1 | 5–13 | 2–12 | ≤ 5 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 3, 5, 7, 11, 13 | 22 … 2850 | 10 … 50 | yes |
| x⁷ + x⁶ + 1 | 3 | 3, 5, 7 | 743 … 116382 | 63, 108, 310 | yes |
| u⁴ + u³ + u (even model of x³ + x + 1) | 1 | 5–13 | 2–14 | ≤ 6 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 3, 5, 7, 11, 13 | 24 … 3968 | 13 … 57 | yes |

The cost of the certificate depends on the model, not just on the curve.
The quartic model of x³ + x + 1 has a larger m and a +1 at infinity, which
gives a bigger box and later witnesses than the cubic model of the same curve.

The last witnesses are the near-misses. At p = 7 in genus 3, four
candidates have a real root pair with |α|/√p ≈ 1.0095. They need
(1.0095)ⁿ to exceed the Stepanov constant (about 9), which first happens
at n = 310, i.e. q = 7³¹⁰. Only the theorem tier reaches that.

The certified tier alone is **inconclusive** in genus 2. With FLINT
(q ≤ 729) 4, 14 and 128 candidates survive at p = 3, 5 and 7; with numpy
(q ≤ 343) it was 6, 42 and 128. The p = 3 survivors show the gap:

- (±3, 4) has |s₇| = 339, so it needs a certified U₇ below that, at q = 2187;
- (±1, −3) first exceeds the certified constant at |s₈| = 607, at q = 6561.

The q = 2187 system has about 41,000 unknowns, and a dense 41k × 41k matrix
mod p needs about 14 GB.

### Kernel backends

`kernel(mat, p, backend)` returns a basis of the kernel mod p. There are two
backends:

- **`flint`** (default when python-flint is installed): `nmod_mat.nullspace`.
- **`numpy`**: our own reduced row echelon form.

Both are exact, and a test checks that they give kernels of the same
dimension. They may return different bases, and certified bounds use the
actual deg R, so `results.md` records which backend produced it; every
certificate is verified either way.

Above `certified_capacity()` unknowns (12,000 for FLINT, 4,000 for numpy),
`a_q_bound` returns the trivial bound. That is sound but useless, so the
tier never guesses past what it computed.

At q = 729 in genus 2 (8,688 unknowns), one certificate takes about 40 s
(about 29 s of it in FLINT's nullspace) and peaks at 3 GB. 𝔽_q addition
works on digit vectors, so the field uses O(q) memory rather than a q²
table.

## Inputs and limits

- **Input, not proved here.** That the zeta function is rational, with its
  functional equation: c_{g+k} = p^k c_{g−k} and a_{pⁿ} = Σαᵢⁿ. The tests
  confirm it by counting for the curves, primes and degrees used, but
  `amplify` assumes it.
- **The theorem tier assumes Stepanov's lemma.** Its proof is above, but
  the code does not check it.
- **Size.** Dense elimination keeps the certified tier at q ≲ 1000 with FLINT
  and q ≲ 400 without; memory, not time, is the limit.
  The theorem tier has no such limit; its cost is the box, which grows like
  p^{g(g+1)/2}. Genus 3 at p = 11 takes minutes.
- **Display only.** `frobenius_angle` and `radius_bound` are genus 1 and
  use floats.
