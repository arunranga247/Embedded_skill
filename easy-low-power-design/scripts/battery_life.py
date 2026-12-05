#!/usr/bin/env python3
"""
Battery life from a duty-cycle profile.

Profile lines (file or --state), comma separated, '#' starts a comment:
    name, current, base                 runs in all the time left over (usually "sleep"); one only
    name, current, static               always on, added on top (regulator Iq, divider, leakage)
    name, current, duration, period     event: this current for 'duration', once every 'period'
    name, charge, period                event given by its measured charge (from current_log.py)

Units: current A mA uA nA (u or the micro sign); time s ms us min h d; charge C mC uC nC mAh.

Examples:
    python battery_life.py profile.txt --battery ER14505
    python battery_life.py --battery CR2032 --state "sleep,2uA,base" --state "ldo,1.6uA,static" \\
        --state "measure,1.2mA,20ms,15min" --state "ble,8mA,4ms,1s"
    python battery_life.py profile.txt --battery CR2032 --target-years 5
    python battery_life.py profile.txt --battery CR2032 --vmin 2.2      (pulse check, buffer capacitor)

Battery values are typical figures for a first estimate; use the cell maker's datasheet for
your load, temperature and cut-off voltage. Standard library only.
"""

import argparse
import re
import sys

# name: (capacity mAh, nominal V, self-discharge fraction per year, internal resistance ohm fresh, note)
BATTERIES = {
    "CR2032":       (225,   3.0, 0.01, 15.0, "coin cell: pulses above a few mA need a buffer capacitor"),
    "CR2450":       (600,   3.0, 0.01, 10.0, "coin cell"),
    "CR2477":       (1000,  3.0, 0.01, 15.0, "coin cell"),
    "2xAA-ALK":     (2500,  3.0, 0.03, 0.4,  "alkaline: capacity falls strongly at cold and high current"),
    "2xAAA-ALK":    (1100,  3.0, 0.03, 0.6,  "alkaline"),
    "2xAA-LIFES2":  (3000,  3.0, 0.01, 0.3,  "lithium iron disulfide AA"),
    "ER14505":      (2600,  3.6, 0.01, 5.0,  "Li-SOCl2 bobbin AA: low pulse current, passivation"),
    "ER14250":      (1200,  3.6, 0.01, 10.0, "Li-SOCl2 1/2 AA"),
    "ER34615":      (19000, 3.6, 0.01, 3.0,  "Li-SOCl2 D cell"),
    "18650":        (3000,  3.6, 0.30, 0.05, "Li-ion: self-discharge plus protection circuit, recharge plan needed"),
    "LIPO-1000":    (1000,  3.7, 0.30, 0.15, "LiPo pouch"),
}

CUR = {"a": 1.0, "ma": 1e-3, "ua": 1e-6, "na": 1e-9}
TIM = {"s": 1.0, "sec": 1.0, "ms": 1e-3, "us": 1e-6, "min": 60.0, "h": 3600.0, "hr": 3600.0,
       "d": 86400.0, "day": 86400.0, "days": 86400.0}
CHG = {"c": 1.0, "mc": 1e-3, "uc": 1e-6, "nc": 1e-9, "mah": 3.6, "uah": 3.6e-3}
NUM = re.compile(r"^\s*([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s*([A-Za-zµμ]*)\s*$")
HOURS_PER_YEAR = 8766.0


def parse(text, table, what):
    m = NUM.match(text)
    if not m:
        raise ValueError(f"cannot read {what} '{text}'")
    unit = m.group(2).replace("µ", "u").replace("μ", "u").lower()
    if unit not in table:
        raise ValueError(f"unknown {what} unit in '{text}' (use {', '.join(sorted(table))})")
    return float(m.group(1)) * table[unit]


def kind_of(text):
    m = NUM.match(text)
    if not m:
        return None
    unit = m.group(2).replace("µ", "u").replace("μ", "u").lower()
    if unit in CUR:
        return "current"
    if unit in CHG:
        return "charge"
    return None


def parse_profile(lines):
    """Return list of dicts: name, kind (base/static/event), avg (A when active), duty, charge, period, peak."""
    items = []
    for no, raw in enumerate(lines, 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        f = [x.strip() for x in line.split(",")]
        try:
            name = f[0]
            if len(f) == 3 and f[2].lower() in ("base", "static"):
                items.append({"name": name, "kind": f[2].lower(), "current": parse(f[1], CUR, "current")})
            elif len(f) == 3 and kind_of(f[1]) == "charge":
                q, period = parse(f[1], CHG, "charge"), parse(f[2], TIM, "time")
                items.append({"name": name, "kind": "event", "charge": q, "period": period,
                              "duration": None, "current": None})
            elif len(f) == 4:
                i, d, period = parse(f[1], CUR, "current"), parse(f[2], TIM, "time"), parse(f[3], TIM, "time")
                if d > period:
                    raise ValueError("duration is longer than the period")
                items.append({"name": name, "kind": "event", "current": i, "duration": d,
                              "period": period, "charge": i * d})
            else:
                raise ValueError("expected 'name, current, base|static', 'name, current, duration, period' "
                                 "or 'name, charge, period'")
            if items[-1].get("period", 1) <= 0:
                raise ValueError("period must be > 0")
        except (ValueError, IndexError) as e:
            raise SystemExit(f"Profile line {no}: '{raw.strip()}': {e}")
    if sum(1 for x in items if x["kind"] == "base") > 1:
        raise SystemExit("Only one 'base' line is allowed (the state that fills the remaining time).")
    if not items:
        raise SystemExit("Empty profile.")
    return items


def average_current(items):
    """Average current in A and per-item contribution list (name, amps, note)."""
    busy = sum(x["duration"] / x["period"] for x in items if x["kind"] == "event" and x["duration"])
    if busy > 1.0:
        raise SystemExit(f"Events take {busy*100:.1f} % of the time: more than 100 %. Check durations and periods.")
    rows = []
    for x in items:
        if x["kind"] == "static":
            rows.append((x["name"], x["current"], "always on"))
        elif x["kind"] == "base":
            rows.append((x["name"], x["current"] * (1.0 - busy), f"{(1-busy)*100:.3f} % of the time"))
        else:
            a = x["charge"] / x["period"]
            if x["duration"]:
                note = f"{fmt_i(x['current'])} for {fmt_t(x['duration'])} every {fmt_t(x['period'])}"
            else:
                note = f"{fmt_q(x['charge'])} every {fmt_t(x['period'])}"
            rows.append((x["name"], a, note))
    return sum(r[1] for r in rows), rows, busy


def fmt_i(a):
    for unit, f in (("A", 1), ("mA", 1e-3), ("uA", 1e-6), ("nA", 1e-9)):
        if abs(a) >= f * 0.9995 or unit == "nA":
            return f"{a/f:.3g} {unit}"


def fmt_t(s):
    for unit, f in (("d", 86400), ("h", 3600), ("min", 60), ("s", 1), ("ms", 1e-3), ("us", 1e-6)):
        if s >= f * 0.9995 or unit == "us":
            return f"{s/f:.3g} {unit}"


def fmt_q(q):
    for unit, f in (("C", 1), ("mC", 1e-3), ("uC", 1e-6), ("nC", 1e-9)):
        if q >= f * 0.9995 or unit == "nC":
            return f"{q/f:.3g} {unit}"


def life_years(cap_mah, usable, sd_per_year, i_avg_a):
    """Years until the usable capacity is used by the load plus self-discharge (of nominal capacity)."""
    load_mah_per_year = i_avg_a * 1000.0 * HOURS_PER_YEAR
    loss = load_mah_per_year + sd_per_year * cap_mah
    return float("inf") if loss <= 0 else cap_mah * usable / loss


def main():
    p = argparse.ArgumentParser(description="Battery life from a duty-cycle profile.")
    p.add_argument("profile", nargs="?", help="profile file (see top of this script)")
    p.add_argument("--state", action="append", default=[], help="profile line, can repeat")
    p.add_argument("--battery", help="preset: " + ", ".join(BATTERIES))
    p.add_argument("--capacity", type=float, help="capacity in mAh (overrides the preset)")
    p.add_argument("--voltage", type=float, help="nominal voltage in V (overrides the preset)")
    p.add_argument("--self-discharge", type=float, help="fraction of capacity lost per year, e.g. 0.02")
    p.add_argument("--resistance", type=float, help="internal resistance in ohm, fresh (overrides the preset)")
    p.add_argument("--usable", type=float, default=0.8,
                   help="usable fraction of capacity for cut-off voltage, temperature and load (default 0.8)")
    p.add_argument("--margin", type=float, default=0.2, help="design margin taken off the result (default 0.2)")
    p.add_argument("--target-years", type=float, help="show the largest average current for this life")
    p.add_argument("--vmin", type=float, help="lowest allowed voltage during pulses (brown-out / radio minimum)")
    p.add_argument("--aging", type=float, default=3.0,
                   help="internal resistance factor at cold / end of life for the pulse check (default 3)")
    a = p.parse_args()

    lines = []
    if a.profile:
        try:
            with open(a.profile, encoding="utf-8") as fh:
                lines += fh.read().splitlines()
        except OSError as e:
            print(f"Cannot read profile: {e}")
            return 2
    lines += a.state
    if not lines:
        p.print_help()
        return 2

    cap, volt, sd, rint, note = None, None, 0.0, None, ""
    if a.battery:
        key = a.battery.upper()
        if key not in BATTERIES:
            print(f"Unknown battery '{a.battery}'. Presets: {', '.join(BATTERIES)}. Or use --capacity.")
            return 2
        cap, volt, sd, rint, note = BATTERIES[key]
    cap = a.capacity if a.capacity is not None else cap
    volt = a.voltage if a.voltage is not None else volt
    sd = a.self_discharge if a.self_discharge is not None else sd
    rint = a.resistance if a.resistance is not None else rint
    if not (0 < a.usable <= 1) or not (0 <= a.margin < 1):
        print("--usable must be in (0, 1] and --margin in [0, 1).")
        return 2

    items = parse_profile(lines)
    i_avg, rows, busy = average_current(items)

    print("Energy budget")
    print(f"  {'item':<16} {'average':>11} {'share':>7}  detail")
    for name, amps, detail in sorted(rows, key=lambda r: -r[1]):
        share = amps / i_avg * 100 if i_avg > 0 else 0
        print(f"  {name:<16} {fmt_i(amps):>11} {share:6.1f}%  {detail}")
    print(f"  {'TOTAL':<16} {fmt_i(i_avg):>11}")
    if not any(x["kind"] == "base" for x in items):
        print("  Note: no 'base' line; time between events is counted as 0 A.")
    top = max(rows, key=lambda r: r[1])
    if i_avg > 0:
        print(f"\nBiggest item: '{top[0]}' ({top[1]/i_avg*100:.0f} % of the charge). Reduce this first.")

    if cap:
        y = life_years(cap, a.usable, sd, i_avg)
        print(f"\nBattery: {a.battery.upper() if a.battery else 'custom'} {cap:g} mAh"
              + (f", {volt:g} V" if volt else "")
              + f", usable {a.usable*100:.0f} %, self-discharge {sd*100:g} %/year")
        if note:
            print(f"  ({note})")
        print(f"Estimated life: {y:.2f} years ({y*12:.1f} months)")
        print(f"With {a.margin*100:.0f} % design margin: {y*(1-a.margin):.2f} years")
        if sd * cap > 0 and i_avg > 0:
            sd_share = sd * cap / (sd * cap + i_avg * 1000 * HOURS_PER_YEAR) * 100
            if sd_share > 20:
                print(f"Self-discharge takes {sd_share:.0f} % of the capacity: a lower-self-discharge cell may help more than firmware.")
        if a.target_years:
            # cap*usable/(I*h + sd*cap) >= T/(1-margin)
            need = a.target_years / (1 - a.margin)
            i_max_mah_per_year = cap * a.usable / need - sd * cap
            if i_max_mah_per_year <= 0:
                print(f"\nTarget {a.target_years:g} years: impossible with this cell (self-discharge alone uses it).")
            else:
                i_max = i_max_mah_per_year / 1000.0 / HOURS_PER_YEAR
                ok = "meets" if i_avg <= i_max else "DOES NOT meet"
                print(f"\nTarget {a.target_years:g} years with margin: average current must be <= {fmt_i(i_max)}"
                      f"; this profile {ok} it ({fmt_i(i_avg)}).")
    elif a.target_years:
        print("\n--target-years needs --battery or --capacity.")

    if a.vmin is not None:
        peaks = [x for x in items if x.get("current")]
        if not peaks or volt is None or rint is None:
            print("\nPulse check needs currents in the profile and --battery (or --voltage and --resistance).")
        else:
            pk = max(peaks, key=lambda x: x["current"])
            v_fresh = volt - pk["current"] * rint
            r_old = rint * a.aging
            v_old = volt * 0.9 - pk["current"] * r_old    # rest voltage near end of life taken as 90 % of nominal
            print(f"\nPulse check: largest current '{pk['name']}' {fmt_i(pk['current'])}")
            print(f"  fresh: {volt:.2f} V - {fmt_i(pk['current'])} x {rint:g} ohm = {v_fresh:.2f} V")
            print(f"  cold / end of life (R x {a.aging:g}, rest {volt*0.9:.2f} V): {v_old:.2f} V   (limit {a.vmin:g} V)")
            if v_old >= a.vmin:
                print("  OK: no buffer capacitor needed for this pulse (keep the normal decoupling).")
            else:
                dv = volt * 0.9 - a.vmin
                if dv <= 0:
                    print("  The battery voltage itself is at or below the limit: choose another cell or lower --vmin.")
                else:
                    dur = pk.get("duration")
                    if dur:
                        c = pk["current"] * dur / dv
                        print(f"  TOO LOW: buffer capacitor C >= I x t / dV = {fmt_i(pk['current'])} x {fmt_t(dur)}"
                              f" / {dv:.2f} V = {c*1e6:.0f} uF (low leakage, low ESR).")
                        if c > 10e-3:
                            print("  That is very large: use a cell with lower resistance, a hybrid layer capacitor / "
                                  "supercapacitor, or a shorter / lower-current pulse.")
                        avg_recharge = pk["current"] * dur / pk["period"]
                        print(f"  Recharge between pulses adds {fmt_i(avg_recharge)} average from the cell "
                              f"(already in the budget); check the capacitor leakage is far below the sleep current.")
                    else:
                        print("  TOO LOW: give the pulse as 'name, current, duration, period' to size a buffer capacitor.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
