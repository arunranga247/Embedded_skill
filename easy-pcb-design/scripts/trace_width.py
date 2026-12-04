#!/usr/bin/env python3
"""
Trace width for a given current, using the IPC-2221 formula.

    I = k * dT^0.44 * A^0.725
      I  = current in amps
      dT = allowed temperature rise in degC
      A  = copper cross-section in square mils
      k  = 0.048 for outer layers, 0.024 for inner layers

WHY: quick, standard starting value. For final power traces, confirm with an
IPC-2152 calculator (KiCad calculator, Saturn PCB Toolkit, or the factory's):
IPC-2152 is based on newer measurements and depends on board thickness and planes.

Examples:
    python trace_width.py --current 2
    python trace_width.py --current 3 --copper-oz 2 --rise 20
    python trace_width.py --current 1 --internal
"""

import argparse
import sys

# CHANGE HERE only if the standard's constants are updated.
K_OUTER = 0.048
K_INNER = 0.024
MIL_PER_OZ = 1.378      # thickness of 1 oz/ft^2 copper in mils (35 um)
MM_PER_MIL = 0.0254


def width_mm(current_a, copper_oz=1.0, rise_c=10.0, internal=False):
    """Return the minimum trace width in mm for the given current."""
    if current_a <= 0 or copper_oz <= 0 or rise_c <= 0:
        raise ValueError("current, copper weight and temperature rise must be above 0")
    k = K_INNER if internal else K_OUTER
    area_mil2 = (current_a / (k * rise_c ** 0.44)) ** (1 / 0.725)
    thickness_mil = copper_oz * MIL_PER_OZ
    return area_mil2 / thickness_mil * MM_PER_MIL


def main():
    p = argparse.ArgumentParser(description="PCB trace width for a current (IPC-2221 formula).")
    p.add_argument("--current", "-i", type=float, required=True, help="current in amps")
    p.add_argument("--copper-oz", "-c", type=float, default=1.0, help="copper weight in oz (default 1 = 35 um)")
    p.add_argument("--rise", "-t", type=float, default=10.0, help="allowed temperature rise in degC (default 10)")
    p.add_argument("--internal", action="store_true", help="trace on an inner layer (default: outer layer)")
    a = p.parse_args()

    try:
        w = width_mm(a.current, a.copper_oz, a.rise, a.internal)
    except ValueError as e:
        print("Error:", e)
        return 2

    layer = "inner" if a.internal else "outer"
    print(f"Current {a.current:g} A, {a.copper_oz:g} oz copper, {a.rise:g} degC rise, {layer} layer")
    print(f"  Minimum width: {w:.2f} mm  ({w / MM_PER_MIL:.0f} mil)")
    print(f"  Suggested:     {max(w * 1.25, 0.15):.2f} mm  (25% margin, not below 0.15 mm)")
    if a.current > 3:
        print("  Above ~3 A: consider a copper pour (zone) or 2 oz copper instead of a trace.")
    print(f"  Vias for this current: at least {max(2, int(a.current * 2 + 0.999))} x 0.3 mm vias.")
    print("  Note: IPC-2221 formula. Confirm final power traces with an IPC-2152 calculator.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
