#!/usr/bin/env python3
"""
RS-485 bus checks (TIA/EIA-485-A rules and transceiver application-note practice).

Examples:
    python rs485_calc.py --devices 12 --unit-load 1
    python rs485_calc.py --devices 40 --unit-load 0.125
    python rs485_calc.py --vcc 3.3 --bias 390                   fail-safe idle voltage
    python rs485_calc.py --vcc 5                                largest bias resistor for 200 mV
    python rs485_calc.py --baud 19200 --length 800              length / speed rule of thumb
    python rs485_calc.py --stub 2 --rise-ns 30                  stub length check
    (options can be combined)

Standard library only.
"""

import argparse
import sys

MAX_UNIT_LOADS = 32           # TIA/EIA-485-A
MIN_FAILSAFE_V = 0.200        # receiver threshold
RATE_LENGTH_PRODUCT = 1e8     # rule of thumb: bit/s x metres <= 10^8, and length <= 1200 m
MAX_LENGTH_M = 1200
VELOCITY_FACTOR = 0.66        # typical twisted pair
C = 3e8


def unit_loads(devices, ul):
    total = devices * ul
    ok = total <= MAX_UNIT_LOADS
    lines = [f"Unit loads: {devices} devices x {ul:g} UL = {total:g} UL (limit {MAX_UNIT_LOADS})"
             + ("  OK" if ok else "  TOO MANY: use 1/4 or 1/8 UL transceivers or a repeater")]
    return lines, ok


def failsafe(vcc, bias, term, terminators):
    r_term = term / terminators if terminators else float("inf")
    lines = []
    ok = True
    if bias:
        v = vcc * r_term / (r_term + 2 * bias)
        ok = v >= MIN_FAILSAFE_V
        lines.append(f"Fail-safe: {vcc:g} V, bias 2 x {bias:g} ohm, {terminators} x {term:g} ohm terminators "
                     f"-> idle A-B = {v * 1000:.0f} mV" + ("  OK (>= 200 mV)" if ok else "  TOO LOW (< 200 mV)"))
        lines.append(f"  Bias current {vcc / (r_term + 2 * bias) * 1000:.1f} mA; fit bias on ONE node only.")
    r_max = (vcc * r_term / MIN_FAILSAFE_V - r_term) / 2
    lines.append(f"  Largest bias resistor for 200 mV at {vcc:g} V with {terminators} terminator(s): "
                 f"{r_max:.0f} ohm (choose the next lower standard value for margin)")
    return lines, ok


def length_check(baud, length):
    limit = min(MAX_LENGTH_M, RATE_LENGTH_PRODUCT / baud)
    ok = length <= limit
    return [f"Length: {length:g} m at {baud} baud; rule-of-thumb limit {limit:.0f} m"
            + ("  OK" if ok else "  TOO LONG: lower the baud rate, use better cable, or add a repeater")], ok


def stub_check(stub, rise_ns):
    limit = rise_ns * 1e-9 * VELOCITY_FACTOR * C / 10
    ok = stub <= limit
    return [f"Stub: {stub:g} m; conservative limit for {rise_ns:g} ns driver rise time = {limit:.2f} m"
            + ("  OK" if ok else "  LONGER than the conservative limit"),
            "  Slew-rate-limited transceivers (rise time often 200-1000 ns, see datasheet) allow much",
            "  longer stubs; at low baud rates ringing also settles before sampling. Keep stubs short anyway."], ok


def main():
    p = argparse.ArgumentParser(description="RS-485 bus checks.")
    p.add_argument("--devices", type=int, help="number of transceivers on the bus")
    p.add_argument("--unit-load", type=float, default=1.0, help="unit load per transceiver: 1, 0.5, 0.25, 0.125")
    p.add_argument("--vcc", type=float, help="bias supply voltage (3.3 or 5)")
    p.add_argument("--bias", type=float, help="bias resistor value in ohm (pull-up = pull-down)")
    p.add_argument("--term", type=float, default=120.0, help="terminator value, default 120 ohm")
    p.add_argument("--terminators", type=int, default=2, help="number of terminators fitted, default 2")
    p.add_argument("--baud", type=int)
    p.add_argument("--length", type=float, help="total cable length in metres")
    p.add_argument("--stub", type=float, help="stub (branch) length in metres")
    p.add_argument("--rise-ns", type=float, default=30.0, help="driver rise time in ns (datasheet), default 30")
    a = p.parse_args()

    results = []
    if a.devices is not None:
        results.append(unit_loads(a.devices, a.unit_load))
    if a.vcc is not None:
        results.append(failsafe(a.vcc, a.bias, a.term, a.terminators))
    if a.baud and a.length is not None:
        results.append(length_check(a.baud, a.length))
    if a.stub is not None:
        results.append(stub_check(a.stub, a.rise_ns))
    if not results:
        p.print_help()
        return 2
    for lines, _ok in results:
        print("\n".join(lines))
    if a.terminators not in (0, 2):
        print(f"NOTE: {a.terminators} terminators: a line needs exactly two, one at each end.")
    return 0 if all(ok for _l, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
