# Stepanov toy: RH for y² = f(x) over 𝔽_p

This is the finite-field skeleton of the auxiliary-polynomial route to RH.
Lattice and Hadamard-covolume arguments of the Alpöge–Claude kind are
reported to be modelled on it.

```
cd experiments/stepanov_toy
python3 -m unittest -v     # 10 tests, < 1 s
python3 report.py          # figure.svg + results.md, about 1 min
```

Dependencies: Python ≥ 3.10 and numpy. The SVG is written by hand.

Status: an exploratory experiment, outside the kernel and not wired into
`pixi run test`. It promotes no claim. All arithmetic deciding the
certificates is exact over 𝔽_p; floats appear only in `frobenius_angle`,
which is used for plotting.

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

The test `test_eigenvalues_on_circle_by_counting_over_Fp2` checks
αᾱ = p independently. It counts points over 𝔽_{p²} by brute force and
confirms a_{p²} = a_p² − 2p.

## Stepanov's method (`stepanov.py`)

Let c = (p−1)/2 and g = f^c, so that g(x) = χ(f(x)). Define
S_ε = {x ∈ 𝔽_p : g(x) = ε}.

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

## What the code proves, per instance

For each p, `stepanov()` does the following:

- builds the condition matrix;
- finds a kernel vector mod p by Gaussian elimination;
- assembles R and checks R ≠ 0;
- in the tests, checks D^k R(a) = 0 for every a ∈ S_ε and every k < M.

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

## Not implemented

- **Stepanov over 𝔽_{p^n}.** This is what the amplification step needs. With
  it, |α^n + ᾱ^n| ≤ C p^{n/2} for all n gives |α| ≤ √p, because the constant
  disappears under the n-th root. Here that step is argued, not computed.
- **Higher genus** (deg f ≥ 5). The code accepts any squarefree f, but
  `a_p` and `frobenius_angle` assume an elliptic curve.
