#!/usr/bin/env python3
"""
Analyse a current log (CSV) exported from a power analyzer.

Finds: average current, sleep floor, peak, wake events (count, duration, charge, period),
how the charge splits between sleep and events, projected battery life, and prints profile
lines for battery_life.py.

Columns are found by header name ('time' / 'timestamp' and 'current'), with units read from
the header such as 'Timestamp(ms)', 'Current(uA)', 'current [A]'. Without units: seconds and
amperes, or give --time-unit / --current-unit. Without a time column give --rate (samples/s).

Usage:
    python current_log.py capture.csv
    python current_log.py capture.csv --capacity 2600 --usable 0.8
    python current_log.py capture.csv --threshold 50uA --merge 5ms
    python current_log.py capture.csv --current-col 1 --rate 100000

Standard library only. Exit code: 0 = OK, 2 = bad input.
"""

import argparse
import csv
import re
import sys
from array import array

CUR = {"a": 1.0, "ma": 1e-3, "ua": 1e-6, "na": 1e-9}
TIM = {"s": 1.0, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "min": 60.0, "h": 3600.0}
HOURS_PER_YEAR = 8766.0


def norm(u):
    return u.replace("µ", "u").replace("μ", "u").strip().lower()


def unit_in_header(h):
    m = re.search(r"[\(\[]\s*([^\)\]]+?)\s*[\)\]]", h)
    return norm(m.group(1)) if m else None


def parse_value(text, table, what):
    m = re.match(r"^\s*([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s*([A-Za-zµμ]*)\s*$", text)
    if not m or norm(m.group(2)) not in table:
        raise argparse.ArgumentTypeError(f"cannot read {what} '{text}' (units: {', '.join(table)})")
    return float(m.group(1)) * table[norm(m.group(2))]


def fmt_i(a):
    for unit, f in (("A", 1), ("mA", 1e-3), ("uA", 1e-6), ("nA", 1e-9)):
        if abs(a) >= f * 0.9995 or unit == "nA":
            return f"{a/f:.3g} {unit}"


def fmt_t(s):
    for unit, f in (("h", 3600), ("min", 60), ("s", 1), ("ms", 1e-3), ("us", 1e-6)):
        if s >= f * 0.9995 or unit == "us":
            return f"{s/f:.3g} {unit}"


def fmt_q(q):
    for unit, f in (("C", 1), ("mC", 1e-3), ("uC", 1e-6), ("nC", 1e-9)):
        if abs(q) >= f * 0.9995 or unit == "nC":
            return f"{q/f:.3g} {unit}"


def pick_col(header, wanted, given):
    if given is not None:
        if given.isdigit():
            return int(given)
        for i, h in enumerate(header):
            if h.strip().lower() == given.strip().lower():
                return i
        raise SystemExit(f"Column '{given}' not found in header {header}")
    for i, h in enumerate(header):
        if any(w in h.lower() for w in wanted):
            return i
    return None


def read_log(path, a):
    t = array("d")
    i = array("d")
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = csv.reader(fh, dialect)
        header = None
        first = None
        for row in rows:
            if not row or row[0].lstrip().startswith("#") and not re.search(r"time|current", row[0], re.I):
                continue
            row = [c.strip().lstrip("#").strip() for c in row]
            try:
                [float(c) for c in row if c != ""]
                first = row                       # numeric row: no header
            except ValueError:
                header = row
            break
        header = header or []
        tcol = pick_col(header, ("time", "timestamp"), a.time_col) if header or a.time_col else None
        icol = pick_col(header, ("current",), a.current_col) if header or a.current_col else None
        if icol is None:
            if first is not None and len(first) >= 2 and a.rate is None:
                tcol, icol = 0, 1
            elif first is not None and len(first) == 1:
                icol = 0
            else:
                raise SystemExit(f"No current column found in header {header}; use --current-col.")
        if a.rate is not None:
            tcol = None
        elif tcol is None:
            raise SystemExit("No time column found: give --time-col or --rate (samples per second).")

        tu = a.time_unit or (unit_in_header(header[tcol]) if header and tcol is not None else None) or "s"
        iu = a.current_unit or (unit_in_header(header[icol]) if header else None) or "a"
        tu, iu = norm(tu), norm(iu)
        if tu not in TIM or iu not in CUR:
            raise SystemExit(f"Unknown unit: time '{tu}' or current '{iu}'. Use --time-unit / --current-unit.")
        tf, cf = TIM[tu], CUR[iu]

        def add(row, n):
            try:
                i.append(float(row[icol]) * cf)
                t.append(float(row[tcol]) * tf if tcol is not None else n / a.rate)
            except (ValueError, IndexError):
                pass

        n = 0
        if first is not None:
            add(first, n)
            n += 1
        for row in rows:
            if row:
                add(row, n)
                n += 1
    return t, i, tu, iu


def percentile(sorted_vals, p):
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def main():
    p = argparse.ArgumentParser(description="Analyse a current log exported from a power analyzer.")
    p.add_argument("csv")
    p.add_argument("--time-col"), p.add_argument("--current-col")
    p.add_argument("--time-unit"), p.add_argument("--current-unit")
    p.add_argument("--rate", type=float, help="samples per second when the file has no time column")
    p.add_argument("--threshold", type=lambda s: parse_value(s, CUR, "current"),
                   help="current that marks a wake event (default: automatic from the sleep floor)")
    p.add_argument("--merge", type=lambda s: parse_value(s, TIM, "time"), default=0.002,
                   help="join events closer than this (default 2ms)")
    p.add_argument("--capacity", type=float, help="battery capacity in mAh for a life estimate")
    p.add_argument("--usable", type=float, default=0.8, help="usable fraction of capacity (default 0.8)")
    p.add_argument("--self-discharge", type=float, default=0.0, help="fraction per year (e.g. 0.01)")
    a = p.parse_args()

    try:
        t, i, tu, iu = read_log(a.csv, a)
    except OSError as e:
        print(f"Cannot read {a.csv}: {e}")
        return 2
    n = len(i)
    if n < 3:
        print("Too few samples.")
        return 2

    # sample intervals (rectangle rule: each sample holds until the next)
    dts = [t[k + 1] - t[k] for k in range(n - 1)]
    if any(d <= 0 for d in dts):
        print("Time column is not increasing; check --time-col / --time-unit.")
        return 2
    dt_typ = sorted(dts)[len(dts) // 2]
    dts.append(dt_typ)
    total_t = sum(dts)
    charge = sum(i[k] * dts[k] for k in range(n))
    avg = charge / total_t

    srt = sorted(i)
    floor = percentile(srt, 0.10)
    floor_med = percentile(srt, 0.30)
    peak = srt[-1]
    thr = a.threshold if a.threshold is not None else max(floor_med * 5, floor_med + 5e-6)

    # events: runs above threshold, merged when gaps are short
    events = []
    k = 0
    while k < n:
        if i[k] >= thr:
            s = k
            while k < n and i[k] >= thr:
                k += 1
            events.append([s, k])            # [start index, end index exclusive]
        else:
            k += 1
    merged = []
    for e in events:
        if merged and t[e[0]] - t[merged[-1][1] - 1] - dts[merged[-1][1] - 1] <= a.merge:
            merged[-1][1] = e[1]
        else:
            merged.append(e)

    sleep_mask_charge = 0.0
    sleep_time = 0.0
    ev = []
    pos = 0
    for s, e in merged:
        for k in range(pos, s):
            sleep_mask_charge += i[k] * dts[k]
            sleep_time += dts[k]
        q = sum(i[k] * dts[k] for k in range(s, e))
        d = sum(dts[k] for k in range(s, e))
        pk = max(i[k] for k in range(s, e))
        ev.append((t[s], d, q, pk))
        pos = e
    for k in range(pos, n):
        sleep_mask_charge += i[k] * dts[k]
        sleep_time += dts[k]
    sleep_avg = sleep_mask_charge / sleep_time if sleep_time > 0 else 0.0
    ev_charge = sum(x[2] for x in ev)

    print(f"Current log: {a.csv}")
    print(f"  samples {n}, duration {fmt_t(total_t)}, sample interval {fmt_t(dt_typ)} "
          f"(units read: time '{tu}', current '{iu}')")
    print(f"  average current   {fmt_i(avg)}")
    print(f"  charge            {fmt_q(charge)}")
    print(f"  sleep floor       {fmt_i(floor)} (10th percentile); average between events {fmt_i(sleep_avg)}")
    print(f"  peak              {fmt_i(peak)}")
    print(f"  event threshold   {fmt_i(thr)}, events joined when closer than {fmt_t(a.merge)}")

    if ev:
        durs = sorted(x[1] for x in ev)
        qs = sorted(x[2] for x in ev)
        starts = [x[0] for x in ev]
        periods = [starts[k + 1] - starts[k] for k in range(len(starts) - 1)]
        print(f"\nWake events: {len(ev)}")
        print(f"  duration  median {fmt_t(percentile(durs, .5))}, max {fmt_t(durs[-1])}")
        print(f"  charge    median {fmt_q(percentile(qs, .5))}, max {fmt_q(qs[-1])}, total {fmt_q(ev_charge)}")
        if periods:
            print(f"  period    median {fmt_t(percentile(sorted(periods), .5))}")
        # group events with similar peak current and charge (within a factor 1.5) to separate
        # kinds of wake-up, for example a measurement and a radio message
        def close(a_, b_):
            return max(a_, b_) <= 1.5 * min(a_, b_) if min(a_, b_) > 0 else a_ == b_

        groups = []
        for x in sorted(ev, key=lambda x: (x[3], x[2])):
            for g in groups:
                gpk = sum(y[3] for y in g) / len(g)
                gq = sum(y[2] for y in g) / len(g)
                if close(x[3], gpk) and close(x[2], gq):
                    g.append(x)
                    break
            else:
                groups.append([x])
        print(f"  share of charge: events {ev_charge/charge*100:.1f} %, between events {sleep_mask_charge/charge*100:.1f} %")
        if len(groups) > 1:
            print("\n  Event kinds (grouped by peak current and charge):")
            for g in groups:
                gq = sum(x[2] for x in g) / len(g)
                gd = sum(x[1] for x in g) / len(g)
                gp = max(x[3] for x in g)
                print(f"    {len(g):4d} x  {fmt_q(gq):>9} each, {fmt_t(gd):>8} long, peak {fmt_i(gp)}")
        print("\nProfile lines for battery_life.py (check the names and periods):")
        print(f"  sleep, {sleep_avg*1e6:.3g}uA, base")
        if len(groups) > 1:
            for n_g, g in enumerate(groups, 1):
                gq = sum(x[2] for x in g) / len(g)
                per = total_t / len(g)
                print(f"  event{n_g}, {gq*1e6:.4g}uC, {per:.4g}s")
        else:
            per = total_t / len(ev)
            print(f"  wake, {ev_charge/len(ev)*1e6:.4g}uC, {per:.4g}s")
        if len(ev) < 3:
            print("  Note: few events in the log; record longer for a reliable period.")
    else:
        print("\nNo wake events above the threshold: the log shows only the sleep current "
              "(or set --threshold lower).")

    if a.capacity:
        load = avg * 1000 * HOURS_PER_YEAR
        years = a.capacity * a.usable / (load + a.self_discharge * a.capacity) if load > 0 else float("inf")
        print(f"\nLife estimate from this log: {years:.2f} years with {a.capacity:g} mAh, "
              f"{a.usable*100:.0f} % usable (no design margin; the log must be a typical period).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
