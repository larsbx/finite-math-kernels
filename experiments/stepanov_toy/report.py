"""Render figure.svg and results.md.

Left panel: normalised Frobenius eigenvalues alpha/sqrt(p) = e^{+-i theta} for
y^2 = x^3 + ax + b over many (p, a, b). This is "RH for curves": every point is
on the unit circle, and conjugation is the inversion w -> 1/conj(w).

Right panel: Stepanov's certified bound for |S_eps| against the true size,
both on the normalised scale (|S| - p/2) / sqrt(p).
"""
from math import cos, pi, sin, sqrt

from stepanov import (a_p, a_q, a_q_bound, a_q_bound_theorem, amplify, certified_capacity,
                      frobenius_angle, stepanov)

F = (1, 1, 0, 1)
STEPANOV_PRIMES = (53, 71, 101, 131, 151, 181, 211, 251, 307)
AMPLIFY = ((3, 5), (5, 3), (7, 3), (11, 2), (13, 2), (17, 2))
CURVES = (('x³ + x + 1', F, (5, 7, 11, 13), 100),
          ('x⁵ + 2x⁴ + 1', (1, 0, 0, 0, 2, 1), (3, 5, 7, 11, 13), 100),
          ('x⁷ + x⁶ + 1', (1, 0, 0, 0, 0, 0, 1, 1), (3, 5, 7), 1000),
          ('x⁴ + x³ + x (even model of x³ + x + 1)', (0, 1, 0, 1, 1), (5, 7, 11, 13), 100),
          ('2x⁶ + x + 1 (even, non-square lc mod 5)', (1, 1, 0, 0, 0, 0, 2), (3, 5, 7, 11, 13), 100))
CERTIFIED_GENUS2 = ((3, 8), (5, 5), (7, 4))  # largest n within certified_capacity() (250,000 unknowns)
CIRCLE_PRIMES = (101, 103, 107, 109, 113)


def nonsingular(a, b, p):
    return (4 * a ** 3 + 27 * b ** 2) % p != 0


def circle_points():
    return [(frobenius_angle((b, a, 0, 1), p), p)
            for p in CIRCLE_PRIMES for a in range(0, p, 7) for b in range(1, p, 9) if nonsingular(a, b, p)]


def stepanov_rows():
    return [(p, e, stepanov(F, p, e)) for p in STEPANOV_PRIMES for e in (1, -1)]


def svg(points, rows) -> str:
    W, H, R, cx, cy = 980, 460, 170, 230, 240
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="13">',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<text x="{cx}" y="30" text-anchor="middle" font-size="15">Frobenius eigenvalues α/√p on the unit circle</text>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#888"/>',
           f'<line x1="{cx - R - 15}" y1="{cy}" x2="{cx + R + 15}" y2="{cy}" stroke="#ccc"/>']
    for theta, _ in points:
        for s in (1, -1):
            x, y = cx + R * cos(theta), cy - s * R * sin(theta)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="#2a6fdb" fill-opacity="0.35"/>')
    theta0 = frobenius_angle(F, 101)
    x0, y0 = cx + R * cos(theta0), cy - R * sin(theta0)
    out += [f'<line x1="{cx + R}" y1="{cy}" x2="{x0:.1f}" y2="{y0:.1f}" stroke="#d1495b" stroke-width="2"/>',
            f'<text x="{cx}" y="{cy + R + 35}" text-anchor="middle" fill="#555">'
            f'{len(points)} curves, p ∈ {{101..113}}; red chord: 1 → α/√p for x³+x+1, p=101</text>']

    # right panel: normalised sizes
    left, right, top, bot = 520, 950, 60, 390
    lo, hi = -2.0, 2.0
    ymap = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    xs = {p: left + 30 + i * (right - left - 60) / (len(STEPANOV_PRIMES) - 1) for i, p in enumerate(STEPANOV_PRIMES)}
    out += [f'<text x="{(left + right) / 2}" y="30" text-anchor="middle" font-size="15">(|S±| − p/2)/√p: true vs Stepanov bound</text>',
            f'<rect x="{left}" y="{ymap(1):.1f}" width="{right - left}" height="{ymap(-1) - ymap(1):.1f}" fill="#eee"/>',
            f'<text x="{right - 5}" y="{ymap(1) - 5:.1f}" text-anchor="end" fill="#777">Hasse–Weil window ±1</text>']
    for v in (-2, -1, 0, 1, 2):
        out.append(f'<text x="{left - 8}" y="{ymap(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for p, e, cert in rows:
        dx = -5 if e == 1 else 5
        x = xs[p] + dx
        t, b = (cert.size_S - p / 2) / sqrt(p), (cert.bound - p / 2) / sqrt(p)
        col = '#2a6fdb' if e == 1 else '#f4a259'
        out += [f'<circle cx="{x:.1f}" cy="{ymap(t):.1f}" r="4" fill="{col}"/>',
                f'<line x1="{x - 5:.1f}" y1="{ymap(b):.1f}" x2="{x + 5:.1f}" y2="{ymap(b):.1f}" stroke="#d1495b" stroke-width="3"/>']
    for p, x in xs.items():
        out.append(f'<text x="{x:.1f}" y="{bot + 20}" text-anchor="middle">{p}</text>')
    out += [f'<text x="{(left + right) / 2}" y="{bot + 45}" text-anchor="middle" fill="#555">'
            'dots: true |S₊| (blue), |S₋| (orange); red ticks: certified upper bound deg R / M</text>',
            '</svg>']
    return '\n'.join(out)


def table(rows) -> str:
    head = ['| p | ε | J | A | M | unknowns | conditions | deg R | true \\|S\\| | bound | (bound−p/2)/√p |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    body = [f'| {p} | {e:+d} | {c.params.J} | {c.params.A} | {c.params.M} | {c.params.unknowns} | '
            f'{c.params.conditions} | {c.deg_R} | {c.size_S} | {c.bound} | {(c.bound - p / 2) / sqrt(p):.2f} |'
            for p, e, c in rows]
    ap = ['', '| p | a_p | 2√p (Hasse) | Stepanov: \\|a_p\\| ≤ |', '|---|---|---|---|']
    ap += [f'| {p} | {a_p(F, p)} | {2 * sqrt(p):.1f} | {a_q_bound(F, p)} |' for p in STEPANOV_PRIMES]
    return '\n'.join(head + body + ap) + '\n'


def amplification_table() -> str:
    """Exact columns (U_n, s_n, witnesses) decide; rho_n is a float for display only."""
    out = ['', '## Amplification over F_{p^n}', '',
           'U_n: certified bound on |a_{p^n}| from Stepanov over F_{p^n}, with no point counting. '
           'A real-root trace a (a² > 4p, |a| ≤ U_1) is excluded at n when |s_n(a)| > U_n. '
           'ρ_n bounds |α|/√p assuming real roots; it is a float, shown for display only.', '',
           '| p | n | q | U_n | true \\|a_q\\| | U_n/√q | ρ_n |', '|---|---|---|---|---|---|---|']
    verdicts = ['', '| p | a_p | real-root candidates | excluded at (a: n) | conclusive |', '|---|---|---|---|---|']
    for p, top in AMPLIFY:
        r = amplify(F, p, top)
        out += [f'| {p} | {n} | {p ** n} | {U} | {abs(a_q(F, p, n))} | {U / sqrt(p ** n):.2f} | {r.radius_bound(n):.3f} |'
                for n, U in r.bounds.items()]
        wit = ', '.join(f'{-c[0]}: {n}' for c, n in sorted(r.witnesses.items())) or '—'
        verdicts.append(f'| {p} | {a_p(F, p)} | {[-c[0] for c in r.candidates] or "none"} | {wit} | {"yes" if r.conclusive else "no"} |')
    return '\n'.join(out + verdicts) + '\n'


def genus_table() -> str:
    """Theorem tier for genus 1-3, and the certified tier where it is inconclusive."""
    out = ['', '## Higher genus', '',
           'y² = f(x), deg f = 2g + 1 or 2g + 2. Box: integer L-polynomials (c_1..c_g) with |s_n| ≤ U_n for n ≤ g. '
           'Candidates: those violating RH (exact Sturm test). Theorem tier: U_n from the parameter count and '
           "Stepanov's lemma. Conclusive = every candidate has a witness n with |s_n| > U_n.", '',
           '| f | g | p | box | RH-violating candidates | last witness n | conclusive |', '|---|---|---|---|---|---|---|']
    for name, f, primes, top in CURVES:
        for p in primes:
            r = amplify(f, p, top, bound=a_q_bound_theorem)
            last = max(r.witnesses.values(), default='—')
            out.append(f'| {name} | {r.g} | {p} | {r.box_size} | {len(r.candidates)} | {last} | '
                       f'{"yes" if r.conclusive else f"no ({len(r.survivors)} left at n ≤ {top})"} |')
    out += ['', f'Certified tier (computed certificates only, backend chosen by size, '
            f'capacity {certified_capacity()} unknowns), genus 2:', '',
            '| p | n ≤ | U_1..U_n | candidates | survivors |', '|---|---|---|---|---|']
    for p, top in CERTIFIED_GENUS2:
        r = amplify(CURVES[1][1], p, top)
        out.append(f'| {p} | {top} | {list(r.bounds.values())} | {len(r.candidates)} | {len(r.survivors)} |')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':  # compute everything first, so an interrupted run leaves the files intact
    rows = stepanov_rows()
    figure = svg(circle_points(), rows)
    results = ('# Stepanov certificates for y² = x³ + x + 1\n\n'
               'R is the least-degree kernel element, so certified bounds do not depend on the kernel '
               'backend; every certificate is verified.\n\n' + table(rows) + amplification_table() + genus_table())
    for name, text in (('figure.svg', figure), ('results.md', results)):
        with open(name, 'w') as fh:
            fh.write(text)
    print(results)
