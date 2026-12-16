# Stepanov certificates for y² = x³ + x + 1

Kernel backend: flint. Certified bounds use the actual deg R, so they depend on which kernel vector the backend returns; every certificate is verified.

| p | ε | J | A | M | unknowns | conditions | deg R | true \|S\| | bound | (bound−p/2)/√p |
|---|---|---|---|---|---|---|---|---|---|---|
| 53 | +1 | 4 | 25 | 6 | 200 | 198 | 203 | 28 | 33 | 0.89 |
| 53 | -1 | 4 | 25 | 6 | 200 | 198 | 203 | 24 | 33 | 0.89 |
| 71 | +1 | 3 | 34 | 5 | 204 | 200 | 259 | 29 | 51 | 1.84 |
| 71 | -1 | 3 | 34 | 5 | 204 | 200 | 259 | 42 | 51 | 1.84 |
| 101 | +1 | 5 | 49 | 8 | 490 | 480 | 486 | 52 | 60 | 0.95 |
| 101 | -1 | 5 | 49 | 8 | 490 | 480 | 486 | 49 | 60 | 0.95 |
| 131 | +1 | 4 | 64 | 7 | 512 | 511 | 612 | 62 | 87 | 1.88 |
| 131 | -1 | 4 | 64 | 7 | 512 | 511 | 612 | 66 | 87 | 1.88 |
| 151 | +1 | 6 | 74 | 10 | 888 | 880 | 880 | 76 | 88 | 1.02 |
| 151 | -1 | 6 | 74 | 10 | 888 | 880 | 880 | 74 | 88 | 1.02 |
| 181 | +1 | 8 | 89 | 13 | 1424 | 1404 | 1358 | 94 | 104 | 1.00 |
| 181 | -1 | 8 | 89 | 13 | 1424 | 1404 | 1358 | 86 | 104 | 1.00 |
| 211 | +1 | 7 | 104 | 12 | 1456 | 1452 | 1443 | 111 | 120 | 1.00 |
| 211 | -1 | 7 | 104 | 12 | 1456 | 1452 | 1443 | 100 | 120 | 1.00 |
| 251 | +1 | 5 | 124 | 9 | 1240 | 1224 | 1419 | 140 | 157 | 1.99 |
| 251 | -1 | 5 | 124 | 9 | 1240 | 1224 | 1419 | 110 | 157 | 1.99 |
| 307 | +1 | 8 | 152 | 14 | 2432 | 2408 | 2400 | 150 | 171 | 1.00 |
| 307 | -1 | 8 | 152 | 14 | 2432 | 2408 | 2400 | 157 | 171 | 1.00 |

| p | a_p | 2√p (Hasse) | Stepanov: \|a_p\| ≤ |
|---|---|---|---|
| 53 | -4 | 14.6 | 16 |
| 71 | 13 | 16.9 | 34 |
| 101 | -3 | 20.1 | 22 |
| 131 | 4 | 22.9 | 46 |
| 151 | -2 | 24.6 | 28 |
| 181 | -8 | 26.9 | 30 |
| 211 | -11 | 29.1 | 32 |
| 251 | -30 | 31.7 | 66 |
| 307 | 7 | 35.0 | 38 |

## Amplification over F_{p^n}

U_n: certified bound on |a_{p^n}| from Stepanov over F_{p^n}, with no point counting. A real-root trace a (a² > 4p, |a| ≤ U_1) is excluded at n when |s_n(a)| > U_n. ρ_n bounds |α|/√p assuming real roots; it is a float, shown for display only.

| p | n | q | U_n | true \|a_q\| | U_n/√q | ρ_n |
|---|---|---|---|---|---|---|
| 3 | 1 | 3 | 3 | 0 | 1.73 | 2.189 |
| 5 | 1 | 5 | 5 | 3 | 2.24 | 2.618 |
| 5 | 2 | 25 | 20 | 1 | 4.00 | 2.058 |
| 5 | 3 | 125 | 26 | 18 | 2.33 | 1.392 |
| 7 | 1 | 7 | 7 | 3 | 2.65 | 2.981 |
| 7 | 2 | 49 | 36 | 5 | 5.14 | 2.309 |
| 7 | 3 | 343 | 74 | 36 | 4.00 | 1.618 |
| 11 | 1 | 11 | 10 | 2 | 3.02 | 3.317 |
| 11 | 2 | 121 | 24 | 18 | 2.18 | 1.603 |
| 13 | 1 | 13 | 10 | 4 | 2.77 | 3.096 |
| 13 | 2 | 169 | 30 | 10 | 2.31 | 1.637 |
| 17 | 1 | 17 | 12 | 0 | 2.91 | 3.221 |
| 17 | 2 | 289 | 36 | 34 | 2.12 | 1.586 |

| p | a_p | real-root candidates | excluded at (a: n) | conclusive |
|---|---|---|---|---|
| 3 | 0 | none | — | yes |
| 5 | -3 | [5, -5] | 5: 3, -5: 3 | yes |
| 7 | 3 | [7, 6, -6, -7] | 7: 3, 6: 3, -6: 3, -7: 3 | yes |
| 11 | -2 | [10, 9, 8, 7, -7, -8, -9, -10] | 10: 2, 9: 2, 8: 2, 7: 2, -7: 2, -8: 2, -9: 2, -10: 2 | yes |
| 13 | -4 | [10, 9, 8, -8, -9, -10] | 10: 2, 9: 2, 8: 2, -8: 2, -9: 2, -10: 2 | yes |
| 17 | 0 | [12, 11, 10, 9, -9, -10, -11, -12] | 12: 2, 11: 2, 10: 2, 9: 2, -9: 2, -10: 2, -11: 2, -12: 2 | yes |

## Higher genus

y² = f(x), deg f = 2g + 1 or 2g + 2. Box: integer L-polynomials (c_1..c_g) with |s_n| ≤ U_n for n ≤ g. Candidates: those violating RH (exact Sturm test). Theorem tier: U_n from the parameter count and Stepanov's lemma. Conclusive = every candidate has a witness n with |s_n| > U_n.

| f | g | p | box | RH-violating candidates | last witness n | conclusive |
|---|---|---|---|---|---|---|
| x³ + x + 1 | 1 | 5 | 11 | 2 | 4 | yes |
| x³ + x + 1 | 1 | 7 | 15 | 4 | 4 | yes |
| x³ + x + 1 | 1 | 11 | 23 | 10 | 5 | yes |
| x³ + x + 1 | 1 | 13 | 27 | 12 | 4 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 3 | 67 | 22 | 10 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 5 | 281 | 162 | 13 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 7 | 743 | 544 | 30 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 11 | 2795 | 2396 | 32 | yes |
| x⁵ + 2x⁴ + 1 | 2 | 13 | 3361 | 2850 | 50 | yes |
| x⁷ + x⁶ + 1 | 3 | 3 | 1235 | 743 | 63 | yes |
| x⁷ + x⁶ + 1 | 3 | 5 | 23527 | 20801 | 108 | yes |
| x⁷ + x⁶ + 1 | 3 | 7 | 124081 | 116382 | 310 | yes |
| x⁴ + x³ + x (even model of x³ + x + 1) | 1 | 5 | 11 | 2 | 5 | yes |
| x⁴ + x³ + x (even model of x³ + x + 1) | 1 | 7 | 17 | 6 | 4 | yes |
| x⁴ + x³ + x (even model of x³ + x + 1) | 1 | 11 | 25 | 12 | 6 | yes |
| x⁴ + x³ + x (even model of x³ + x + 1) | 1 | 13 | 29 | 14 | 5 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 3 | 73 | 24 | 13 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 5 | 291 | 172 | 15 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 7 | 757 | 558 | 35 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 11 | 3063 | 2662 | 37 | yes |
| 2x⁶ + x + 1 (even, non-square lc mod 5) | 2 | 13 | 4481 | 3968 | 57 | yes |

Certified tier (computed certificates only, backend flint, capacity 12000 unknowns), genus 2:

| p | n ≤ | U_1..U_n | candidates | survivors |
|---|---|---|---|---|
| 3 | 6 | [3, 9, 27, 54, 96, 150] | 22 | 4 |
| 5 | 4 | [5, 25, 50, 106] | 162 | 14 |
| 7 | 3 | [7, 34, 114] | 318 | 128 |
