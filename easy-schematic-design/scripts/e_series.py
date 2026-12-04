#!/usr/bin/env python3
"""
Standard component values (IEC 60063 E-series) and value codes (IEC 60062).

Examples:
    python e_series.py --nearest 4.6k                     nearest E24 value(s) to 4.6 kOhm
    python e_series.py --nearest 3.3n --series E12        capacitors too (n, p, u)
    python e_series.py --code 4700                        4700 Ohm -> 4K7
    python e_series.py --divider --vin 24 --vout 3.0      resistor pair, E96 by default
    python e_series.py --divider --vin 3.3 --vout 0.8     regulator feedback (vout = Vref)
    python e_series.py --led --vsupply 3.3 --vf 2.0 --current 0.002

Values can be written as 4K7, 4k7, 4.7k, 4700, 100R, 2R2, R47, 1M, 100n, 4u7, 22p.
Standard library only.
"""

import argparse
import math
import re
import sys

# IEC 60063. E3-E24 are historical values (not all follow the formula), so they are listed.
E_SERIES = {
    "E3": [1.0, 2.2, 4.7],
    "E6": [1.0, 1.5, 2.2, 3.3, 4.7, 6.8],
    "E12": [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2],
    "E24": [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
            3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1],
}


def _formula_series(n):
    """E48, E96, E192: 10^(i/n) rounded to 3 significant figures (one listed exception)."""
    values = [round(10 ** (i / n), 2) for i in range(n)]
    if n == 192:
        values = [9.20 if abs(v - 9.19) < 1e-9 else v for v in values]   # IEC 60063 uses 9.20
    return values


for _n in (48, 96, 192):
    E_SERIES[f"E{_n}"] = _formula_series(_n)

# Multiplier letters. Resistors: R K M G (IEC 60062). Capacitors / inductors: p n u m.
MULT = {"R": 1.0, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12,
        "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3}


def parse_value(text):
    """'4K7' -> 4700.0, '4.7k' -> 4700.0, '100n' -> 1e-07, '2R2' -> 2.2. Returns None if unreadable."""
    s = text.strip().replace(" ", "").replace("Ω", "").replace("ohm", "").replace("Ohm", "")
    s = re.sub(r"[FfHh]$", "", s) if re.search(r"[pnuµm][FfHh]$", s) else s
    if not s:
        return None
    s = s.replace("k", "K").replace("r", "R")
    m = re.fullmatch(r"(\d*)([RKMGTpnuµm])(\d*)", s)          # letter as decimal point: 4K7, R47
    if m and (m.group(1) or m.group(3)):
        whole, letter, frac = m.group(1) or "0", m.group(2), m.group(3)
        return float(f"{whole}.{frac or 0}") * MULT[letter]
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([RKMGTpnuµm]?)", s)    # 4.7K, 4700, 100n
    if m:
        return float(m.group(1)) * MULT.get(m.group(2), 1.0)
    return None


def code(value, kind="R"):
    """IEC 60062-style code. kind 'R' for resistors, 'C' for capacitors / inductors."""
    if value <= 0:
        raise ValueError("value must be above 0")
    if kind == "R":
        steps = [(1e9, "G"), (1e6, "M"), (1e3, "K"), (1.0, "R")]
    else:
        steps = [(1e-3, "m"), (1e-6, "u"), (1e-9, "n"), (1e-12, "p")]
    mult, letter = steps[-1]
    for m, l in steps:
        if value >= m * 0.9999:
            mult, letter = m, l
            break
    scaled = f"{value / mult:.3g}"
    if "e" in scaled:                          # very large numbers: plain format
        scaled = f"{value / mult:.0f}"
    whole, _, frac = scaled.partition(".")
    if whole == "0":                           # 0.47 -> R47, 0.1 -> R10
        return letter + frac.ljust(2, "0")
    if not frac and len(whole) == 1:           # 1K0, 4R0
        frac = "0"
    return whole + letter + frac


def decade_values(series, low, high):
    """All values of a series between low and high (inclusive)."""
    base = E_SERIES[series]
    out = []
    for exp in range(int(math.floor(math.log10(low))) - 1, int(math.ceil(math.log10(high))) + 1):
        for b in base:
            v = round(b * 10 ** exp, 12)
            if low * 0.999 <= v <= high * 1.001:
                out.append(v)
    return sorted(set(out))


def nearest(value, series="E24"):
    """Return (below, above, closest) standard values around value."""
    candidates = decade_values(series, value / 20, value * 20)
    below = max([v for v in candidates if v <= value * 1.000001], default=None)
    above = min([v for v in candidates if v >= value * 0.999999], default=None)
    closest = min(candidates, key=lambda v: abs(math.log(v / value)))
    return below, above, closest


def divider(vin, vout, series="E96", rmin=1e3, rmax=1e6, top=3):
    """Best (R1 top, R2 bottom) pairs for Vout = Vin x R2 / (R1 + R2)."""
    if not 0 < vout < vin:
        raise ValueError("need 0 < vout < vin")
    ratio = vin / vout - 1                     # R1 / R2
    values = decade_values(series, rmin, rmax)
    results = []
    for r2 in values:
        r1_ideal = r2 * ratio
        if not rmin <= r1_ideal <= rmax:
            continue
        r1 = min(values, key=lambda v: abs(v - r1_ideal))
        actual = vin * r2 / (r1 + r2)
        results.append((abs(actual - vout) / vout, r1 + r2, r1, r2, actual))
    # Smallest error first; among equal errors prefer a total near 10K-100K (low noise, low current).
    results.sort(key=lambda t: (round(t[0], 5), abs(math.log10(t[1]) - 4.5)))
    return results[:top]


def main():
    p = argparse.ArgumentParser(description="Standard values (IEC 60063) and codes (IEC 60062).")
    p.add_argument("--series", default=None, help="E6, E12, E24, E48, E96, E192 (default E24; E96 for --divider)")
    p.add_argument("--nearest", metavar="VALUE", help="find the nearest standard value, e.g. 4.6k or 3.3n")
    p.add_argument("--code", metavar="VALUE", help="show the IEC 60062 code of a value, e.g. 4700 or 100n")
    p.add_argument("--divider", action="store_true", help="choose a resistor pair for --vin -> --vout")
    p.add_argument("--vin", type=float)
    p.add_argument("--vout", type=float)
    p.add_argument("--led", action="store_true", help="LED series resistor for --vsupply --vf --current")
    p.add_argument("--vsupply", type=float)
    p.add_argument("--vf", type=float)
    p.add_argument("--current", type=float, help="LED current in amps, e.g. 0.002")
    a = p.parse_args()

    def kind_of(text):
        return "C" if re.search(r"[pnuµ]|\d+m\d*$|F$", text.strip()) else "R"

    if a.nearest:
        series = a.series or "E24"
        v = parse_value(a.nearest)
        if v is None:
            print(f"Cannot read value '{a.nearest}'")
            return 2
        k = kind_of(a.nearest)
        below, above, closest = nearest(v, series)
        print(f"{a.nearest} -> {series}: below {code(below, k)}, above {code(above, k)}, "
              f"closest {code(closest, k)} ({(closest / v - 1) * 100:+.1f} %)")
        return 0

    if a.code:
        v = parse_value(a.code)
        if v is None:
            print(f"Cannot read value '{a.code}'")
            return 2
        print(f"{a.code} -> {code(v, kind_of(a.code))}")
        return 0

    if a.divider:
        if a.vin is None or a.vout is None:
            print("--divider needs --vin and --vout")
            return 2
        series = a.series or "E96"
        try:
            pairs = divider(a.vin, a.vout, series)
        except ValueError as e:
            print("Error:", e)
            return 2
        print(f"Divider {a.vin:g} V -> {a.vout:g} V with {series} values (R1 top, R2 bottom):")
        for err, total, r1, r2, actual in pairs:
            print(f"  R1 {code(r1):>6}  R2 {code(r2):>6}  -> {actual:.4f} V ({err * 100:.2f} % error), "
                  f"current {a.vin / total * 1e6:.0f} uA")
        print("  Regulator feedback: use --vin = Vout and --vout = Vref; R1 = top (output to FB).")
        print("  Add the resistor tolerance to the error for the worst case (about 2 x tolerance).")
        return 0

    if a.led:
        if None in (a.vsupply, a.vf, a.current) or a.vsupply <= a.vf or a.current <= 0:
            print("--led needs --vsupply above --vf, and --current above 0")
            return 2
        r = (a.vsupply - a.vf) / a.current
        series = a.series or "E12"
        _below, above, _closest = nearest(r, series)
        i = (a.vsupply - a.vf) / above
        print(f"LED: R = ({a.vsupply:g} - {a.vf:g}) / {a.current:g} A = {r:.0f} Ohm -> use {code(above)} ({series}, next higher)")
        print(f"  Actual current {i * 1000:.2f} mA, resistor power {i * i * above * 1000:.1f} mW")
        return 0

    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
