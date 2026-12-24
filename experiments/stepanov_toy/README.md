# Stepanov toy: RH for y² = f(x) over 𝔽_q, any genus, with amplification

This is the finite-field skeleton of the auxiliary-polynomial route to the
Riemann hypothesis for curves over finite fields. It was prompted by the
announcement, on 20 November 2026, of the Alpöge–Claude Lean proof of RH and
of GRH for Dirichlet L-functions. That proof's public accounts
(arXiv:2612.09198, arXiv:2612.00887) do not mention Stepanov's method, and
nothing here depends on the proof or is evidence about it.

```
cd experiments/stepanov_toy
python3 -m unittest -v     # 53 tests: ~60 s with FLINT, a few minutes without (3 skipped)
python3 report.py          # figure.svg + results.md, about 2 h (q = 6561), ~9 GB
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
|S_ε| ≤ p/2 + O(√p).

From |S_+| + |S_−| = p − z, where z is the number of roots of f, we get
|a_p| = ||S_−| − |S_+|| ≤ 2B − (p − z).

### Extension fields

f has coefficients in 𝔽_p, so the vanishing conditions do too. The linear
system is still solved mod p, and an 𝔽_p solution is also an 𝔽_q solution.
𝔽_q itself (the `GF` class, built from exp/log tables of a primitive
element) is needed only to count S_ε and to cross-check R in the tests. The
modulus is the first primitive x^n + Σ tᵢxⁱ in a fixed scan order. Each
candidate is tested exactly: it must be irreducible, i.e.
gcd(x^{p^i} − x, f) = 1 for i ≤ n/2, and x must have order q − 1, i.e.
x^{(q−1)/r} ≠ 1 for each prime r | q − 1 (`is_primitive`). Only the chosen
modulus is expanded into tables.

## What the code proves, per instance

For each q = pⁿ, `stepanov()` does the following:

- builds the condition matrix (`ConditionRows`, served band by band);
- finds the kernel mod p by Gaussian elimination, and takes its least-degree element;
- assembles R;
- runs `Certificate.verify`, and raises if it fails.

`Certificate.verify` checks that R ≠ 0 and that (x − a)^M | R for every
a ∈ S_ε. S_ε is the set of 𝔽_q-roots of f^c − ε, and x^q − x is
squarefree, so ∏_{a∈S_ε}(x − a) is V = gcd(x^q − x, f^c − ε) ∈ 𝔽_p[x]
(`level_polynomial`). The coprime factors (x − a)^M all divide R exactly
when V^M | R. Both checks are exact in 𝔽_p[x]. As a cross-check, deg V must
equal |S_ε| as counted by characters in 𝔽_q. The tests also evaluate
D^k R(a) = 0 in 𝔽_q directly, and check that perturbed certificates fail.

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
| certified | `a_q_bound` | computed R, `Certificate.verify` passed | nothing beyond the derivation; but within a memory and time budget (`certified_params`) |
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

In genus 2 the certified tier alone, with no lemma assumed, is
**conclusive at p = 3** and inconclusive at p = 5 and 7. With frontal
elimination and band-by-band assembly (up to q = 3⁸, 5⁵, 7⁴), 0, 4 and 50
candidates survive at p = 3, 5 and 7. With budgeted parameters (up to
q = 5⁶ and 7⁵, recorded below), it is 4 and 48. Earlier backends left more:

| backend | reach | survivors at p = 3, 5, 7 |
|---|---|---|
| numpy | q ≤ 343 | 6, 42, 128 |
| dense FLINT | q ≤ 729 | 4, 14, 128 |
| frontal, whole matrix | q ≤ 2187 | 2, 14, 128 |

The last two p = 3 survivors fall as follows:

- **(±3, 4)** falls at q = 2187: |s₇| = 339 > U₇ = 262. There are 41,458
  unknowns, and for ε = 1, deg R = 42,795 against the parameter bound 45,921.
- **(±1, −3)** falls at q = 6561: |s₈| = 607 > U₈ = 444. There are 216,348
  unknowns, and for both signs deg R = 220,500, so B = 3500. The parameter
  bound alone gives B = 3644 and U₈ = 732, which would not be enough, so the
  least-degree choice of R is what decides this case. That choice is
  exact: R is a verified element of the kernel, not an estimate.

q = 3⁹ = 19683 was also run. With no candidates left at p = 3, it only
records a bound. The budgeted parameters (M = 53, A = 6891, J = 27: 372,114
unknowns) give B = 10714 from the count. Both signs were certified and
verified at deg R = 563,765 (|S₊| = 9923, |S₋| = 9760), so B = 10637 and
U₉ = 1596. The true trace there is a_q = −163, and the theorem tier at the
a-priori optimum (1.26 M unknowns) gives U₉ = 1274.

At p = 5 the four survivors are (±3, 3) with |s₆| = 531 and (±2, −2) with
|s₆| = 776. q = 15625 does not reach them. The a-priori optimum there
(1,015,300 unknowns, about 82 GB of pivots) would give only U₆ = 1128.
The budgeted parameters (M = 53, A = 6891, J = 27: 372,114 unknowns) give
B = 8532 from the count. Both signs were certified and verified at
deg R = 448,112, so B = 8454 and U₆ = 1288. The least-degree saving was
0.9% here, against 4% at q = 6561, so it does not carry over in general.
The next witnesses for these candidates would be at n = 7, with
|s₇| = 1389 for (±3, 3) and 1066 for (±2, −2). q = 78125 was run too, and it
excludes nothing, as the parameters predicted. Even the a-priori optimum
there (9.9 M unknowns) gives only U₇ = 2504. The budgeted parameters (the
same shape, 372,114 unknowns) give B = 42140 from the count. Both signs were
certified and verified at deg R = 2,229,362, so B = 42063 and U₇ = 6006, a
0.18% saving. For these candidates, even the theorem tier at the a-priori
optimum first succeeds at n = 9 for (±2, −2) and n = 13 for (±3, 3). So at
p = 5 the certified tier stops at 4 survivors on any feasible machine.

At p = 7, q = 16807 (n = 5) excludes 2 of the 50 survivors, leaving 48.
The budgeted parameters are the same shape as at q = 15625 (M = 53,
A = 6891, J = 27: 372,114 unknowns). The count gives B = 9167 and
U₅ = 1532, which excludes nothing. Both signs were certified and verified
at deg R = 481,805, so B = 9090 and U₅ = 1378. That excludes
**(±4, 21)** with |s₅| = 1444, with a least-degree saving of 0.84%. The
next largest |s₅| values among the 48 left are 1342 and 1308, just below
U₅. The a-priori optimum (1,008,120 unknowns, about 70 GB) would give
U₅ = 1164 and exclude 6.

q = 7⁶ = 117649 was run next, and it excludes nothing, as the parameters
predicted. The budgeted parameters (the same shape, 372,114 unknowns) give
B = 63394 from the count. Both signs were certified and verified at
deg R = 3,355,802, so B = 63317 and U₆ = 8990, a 0.12% saving. The 48
survivors have |s₆| ≤ 4580. The a-priori optimum (18.2 M unknowns) would
give U₆ = 3080 and exclude 8. So at p = 7 the certified tier stops at 48 on
this machine.

These runs are recorded here, not in `results.md`: `report.py` stops
at q = 3125 and 2401 for p = 5 and 7, since each larger run takes about
2 h. To reproduce, run `a_q_bound((1, 0, 0, 0, 2, 1), p, n)` with
(p, n) = (3, 9), (5, 6), (5, 7), (7, 5) or (7, 6); each takes about 2 h and about 9 GB.

### Kernel backends

`kernel(mat, p, backend)` returns a basis of the kernel mod p. There are three
backends, chosen by size (`default_backend(unknowns)`):

- **`flint`** (≤ 12,000 unknowns, when python-flint is installed): `nmod_mat.nullspace`.
- **`numpy`** (≤ 4,000): our own reduced row echelon form.
- **`frontal`** (≤ 400,000): block elimination along the band, fetching rows on demand, below.

All are exact, and tests check that they give kernels of the same
dimension. They return different bases, so `stepanov` takes the canonical
element: the kernel vector whose highest-degree unknown is lowest
(`least_degree`). R, and so every certified bound, is the same whatever the
backend; a test checks this. Every certificate is verified.

**Band structure.** Column (kind, j, t), the t-th coefficient of rⱼ or sⱼ, is
stored at (2t + kind)·J + j. Since Dⁱxᵗ is a monomial, that column meets
block k of the conditions only at degrees t − k … t − k + km, so ordering
by t first makes the matrix banded: at q = 2187 every row spans at most
7,145 of 41,458 columns, and at q = 6561 at most 22,573 of 216,348.

**Band-by-band assembly** (`ConditionRows`). The entry at row (k, r) and
column (kind, j, t) is a template value T[kind, k, t, w] with
w = r − j − t + k. That is the coefficient of degree w of binom(t, k)·f^k
(kind 0) or of ε Σᵢ binom(t, i)·f^i h_{k−i} shifted by k − i (kind 1). It
is zero unless 0 ≤ w ≤ km and 0 ≤ r − j ≤ A − 1 + k(m − 1). Only T
(0.13 GB at q = 6561) is stored. `block(rows, c0, c1)` produces any dense
sub-block on demand, and `spans()` gives each row's first and last
possible column in closed form. `condition_matrix` is `dense()` of the
same object, so the dense and streamed matrices cannot disagree; a test
also checks block against dense, and spans against the actual support.

**Frontal elimination** (`_kernel_frontal`). Columns are taken in chunks of
512. Every row whose span starts in the chunk is fetched into a dense int8
front, so no row outside the front touches the chunk. Independent rows P and columns C of the chunk
with L[P, C] invertible come from two small RREFs; the other front rows are
cleared by one rank-|P| update, and the P rows are stored. The update runs
in float BLAS, tiled, and is exact: every partial sum is an integer below
inner·(p − 1)², so float32 is used under 2²⁴ and float64 under 2⁵³
(`_matmul` asserts the bound). Kernel vectors are all free
columns at once, back-substituted through the stored blocks in reverse.
Only row operations are used, so the result is exact for any matrix; the
band only makes it fast.

**Budgeted parameters** (`certified_params`). The frontal kernel stores
about conditions × band int8 pivot entries, with band ≈ 2JMm, and does
about conditions × band² work. Those estimates were 274 M and 4.50 G
against 276 M and 4.61 G measured at q = 2187 and 6561. The certified tier
uses `choose_params` when that fits 6 GB, 3·10¹⁴ work and 400,000
unknowns. Otherwise it takes the best bound over (M, A) that fits, with A
below its maximum: Stepanov's range only needs 2(A − 1) + m < q. That
costs bound, not soundness. If nothing fits, or the bound would be trivial,
`a_q_bound` returns the trivial bound, so the tier never guesses past what
it computed.

Measured costs in genus 2 at p = 3, per certificate:

| q | unknowns | time | memory | kernel dimension |
|---|---|---|---|---|
| 729 | 8,688 | about 12 s | 0.4 GB | 615 |
| 2187 | 41,458 | about 80 s | 1.4 GB | 1,997 |
| 6561 | 216,348 | about 40 min | about 8.5 GB peak | 5,780 |
| 15625 (p = 5, budgeted) | 372,114 | about 55 min + 6 min verify | about 8.7 GB peak | 4,064 |
| 16807 (p = 7, budgeted) | 372,114 | about 47 min + 5 min verify | about 8.6 GB peak | 4,057 |
| 78125 (p = 5, budgeted) | 372,114 | about 47 min + 8 s verify | about 8.7 GB peak | 4,064 |
| 117649 (p = 7, budgeted) | 372,114 | about 47 min + 20 s verify | about 8.7 GB peak | 4,057 |
| 19683 (p = 3, budgeted) | 372,114 | about 40 min + 1 s verify | about 8.6 GB peak | 4,063 |

At q = 729, dense FLINT took 40 s and 3 GB. At q = 6561, 4.6 G stored
pivot entries (int8) dominate the memory, and verification takes 40 s. 𝔽_q addition
works on digit vectors, so the field uses O(q) memory rather than a q²
table. Products, quotients and gcds in 𝔽_p[x] above 10⁷ coefficient
products run in FLINT's `nmod_poly`, which is exact and checked against
the numpy path. That makes verification at q = 78125 (V^M of degree about
2·10⁶) take seconds.

## Inputs and limits

- **Input, not proved here.** That the zeta function is rational, with its
  functional equation: c_{g+k} = p^k c_{g−k} and a_{pⁿ} = Σαᵢⁿ. The tests
  confirm it by counting for the curves, primes and degrees used, but
  `amplify` assumes it.
- **The theorem tier assumes Stepanov's lemma.** Its proof is above, but
  the code does not check it.
- **Size.** Memory is now the stored pivot rows, about rank × band width
  (int8), plus the kernel basis, not the matrix.
  The theorem tier has no such limit; its cost is the box, which grows like
  p^{g(g+1)/2}. Genus 3 at p = 11 takes minutes.
- **Display only.** `frobenius_angle` and `radius_bound` are genus 1 and
  use floats.
