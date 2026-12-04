#!/usr/bin/env python3
"""
Check KiCad schematic files (.kicad_sch, KiCad 6 and later) against the skill's standards.

What it checks, for every placed part (power symbols #PWR / #FLG are skipped):
  - Designator annotated (no 'R?'), no duplicates across all sheets
  - Designator prefix is a standard one (IEEE 315 / ASME Y14.44 style table)
  - Value filled in (not empty, not just the symbol name like 'R' or 'C')
  - Value readable, and resistor / capacitor / inductor values on the IEC 60063 E-series
  - Footprint assigned (for parts placed on the board)
  - Manufacturer part number field filled (for parts in the BOM)
  - Title block: title, revision and date on every sheet

It does not replace the tool's ERC: run both.

Usage:
    python check_schematic.py project_folder        all .kicad_sch files in the folder
    python check_schematic.py board.kicad_sch       one file

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad input.
Standard library only.
"""

import math
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e_series import E_SERIES, parse_value  # noqa: E402  (same folder)

# CHANGE HERE: prefixes your company accepts (IEEE 315 / ASME Y14.44 style + common practice).
STANDARD_PREFIXES = {
    "A", "ANT", "BT", "BZ", "C", "CR", "D", "DS", "E", "F", "FB", "FID", "FL", "H", "J", "JP",
    "K", "L", "LED", "LS", "M", "MH", "MOV", "NT", "P", "PS", "Q", "R", "RN", "RT", "RV", "S",
    "SW", "T", "TP", "U", "VR", "X", "Y",
}
# Parts that normally have no manufacturer part number
# Library symbol names that are only placeholders: a value equal to them means "not set"
GENERIC_SYMBOLS = {"R", "R_US", "R_SMALL", "C", "C_SMALL", "CP", "C_POLARIZED", "L", "L_SMALL", "D",
                   "LED", "FUSE", "CRYSTAL", "FERRITEBEAD", "Q_NPN_BEC", "Q_NMOS_GSD", "Q_PMOS_GSD"}
NO_MPN_PREFIXES = {"TP", "MH", "H", "FID", "NT", "JP", "LOGO"}
# Field names accepted as a manufacturer / supplier part number (lower case)
MPN_FIELDS = {"mpn", "manufacturer part number", "mfr part number", "mfr pn", "mfr. part #",
              "manufacturer_part_number", "part number", "lcsc", "lcsc part", "lcsc part #",
              "supplier part number", "supplier pn"}
# Resistors are checked against E192 (covers E3-E192 except a few historic E24 values, checked too),
# capacitors and inductors against E24.
VALUE_PREFIXES = {"R", "C", "L"}


# ---------------------------------------------------------------------------
# A small S-expression reader (KiCad files are nested lists in brackets)
# ---------------------------------------------------------------------------
TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse_sexpr(text):
    stack = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            done = stack.pop()
            stack[-1].append(done)
        elif tok.startswith('"'):
            stack[-1].append(tok[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            stack[-1].append(tok)
    return stack[0][0] if stack[0] else []


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def first(node, name):
    found = children(node, name)
    return found[0] if found else None


def flag(node, name, default="yes"):
    f = first(node, name)
    return f[1] if f and len(f) > 1 else default


# ---------------------------------------------------------------------------
# Reading parts and title blocks
# ---------------------------------------------------------------------------
def read_sheet(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        root = parse_sexpr(fh.read())
    if not root or root[0] != "kicad_sch":
        return None, None
    title = {}
    tb = first(root, "title_block")
    if tb:
        for key in ("title", "rev", "date", "company"):
            f = first(tb, key)
            title[key] = f[1] if f and len(f) > 1 else ""
    parts = []
    for sym in children(root, "symbol"):            # top-level only: lib_symbols are skipped
        props = {}
        for prop in children(sym, "property"):
            if len(prop) >= 3:
                props[prop[1]] = prop[2]
        unit_node = first(sym, "unit")
        unit = unit_node[1] if unit_node else "1"
        refs = []
        for inst in children(sym, "instances"):     # KiCad 7/8: one reference per sheet instance
            for proj in children(inst, "project"):
                for p in children(proj, "path"):
                    r = first(p, "reference")
                    u = first(p, "unit")
                    if r:
                        refs.append((r[1], u[1] if u else unit))
        if not refs:
            refs = [(props.get("Reference", "?"), unit)]
        lib = first(sym, "lib_id")
        for ref, u in refs:
            parts.append({
                "ref": ref, "unit": u, "props": props,
                "lib": lib[1] if lib else "",
                "in_bom": flag(sym, "in_bom") == "yes",
                "on_board": flag(sym, "on_board") == "yes",
                "dnp": flag(sym, "dnp", "no") == "yes",
                "sheet": os.path.basename(path),
            })
    return parts, title


def prefix_of(ref):
    m = re.match(r"([A-Za-z_]+)", ref)
    return m.group(1).upper() if m else ""


def on_series(value, series):
    """True if value (in base units) is a member of the E-series, any decade."""
    if value <= 0:
        return False
    mant = value / 10 ** math.floor(math.log10(value) + 1e-9)
    bases = E_SERIES[series] + E_SERIES["E24"] + [10.0]
    return any(abs(mant - b) < 0.001 * b for b in bases)   # values are exact to 3 significant figures


def value_number(value):
    """'14K3 1%' -> '14K3'; '4.7 k' -> '4.7k'; '10 kilo' -> '10kilo' (then unreadable)."""
    tokens = value.split()
    if len(tokens) > 1 and tokens[1].isalpha() and tokens[1].upper() not in ("DNP", "NF", "NC"):
        return tokens[0] + tokens[1]
    return tokens[0]


def mpn_of(props):
    for k, v in props.items():
        if k.strip().lower() in MPN_FIELDS and v.strip() and v.strip() != "~":
            return v.strip()
    return ""


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check(path):
    if os.path.isdir(path):
        files = []
        for root, _d, names in os.walk(path):
            files += [os.path.join(root, n) for n in names if n.endswith(".kicad_sch")]
    elif path.endswith(".kicad_sch") and os.path.isfile(path):
        files = [path]
    else:
        print(f"Not a .kicad_sch file or a folder: {path}")
        return 2
    if not files:
        print(f"No .kicad_sch files found in {path}")
        return 2

    errors, warnings, infos = [], [], []
    all_parts = []
    for f in sorted(files):
        parts, title = read_sheet(f)
        name = os.path.relpath(f, path) if os.path.isdir(path) else os.path.basename(f)
        if parts is None:
            warnings.append(f"{name}: not a KiCad 6+ schematic (older .sch files are not read)")
            continue
        missing = [k for k in ("title", "rev", "date") if not (title or {}).get(k)]
        if missing:
            warnings.append(f"{name}: title block missing {', '.join(missing)}")
        all_parts += parts

    real = [p for p in all_parts if not p["ref"].startswith("#")]
    seen = Counter((p["ref"], p["unit"]) for p in real)
    no_datasheet = 0
    off_series = []
    for (ref, unit), n in seen.items():
        if n > 1 and not ref.endswith("?"):
            errors.append(f"{ref}: used {n} times (unit {unit}) - re-annotate")

    reported = set()
    for p in real:
        ref, props = p["ref"], p["props"]
        if ref in reported:                     # multi-unit parts: report once
            continue
        reported.add(ref)
        where = f"{ref} ({p['sheet']})"
        if ref.endswith("?"):
            errors.append(f"{where}: not annotated")
            continue
        pre = prefix_of(ref)
        if pre not in STANDARD_PREFIXES:
            warnings.append(f"{where}: prefix '{pre}' is not in the standard designator table")
        value = props.get("Value", "").strip()
        sym_name = p["lib"].split(":")[-1].upper()
        placeholder = value.upper() == pre or (value.upper() == sym_name and sym_name in GENERIC_SYMBOLS)
        if not value or value == "~" or (placeholder and pre not in NO_MPN_PREFIXES):
            warnings.append(f"{where}: value not set ('{value}')")
        elif pre in VALUE_PREFIXES and not p["dnp"]:
            v = parse_value(value_number(value))
            if v is None:
                warnings.append(f"{where}: value '{value}' not readable - use 4K7 / 4.7k / 100n style")
            elif v > 0 and not on_series(v, "E192" if pre == "R" else "E24"):
                off_series.append(f"{ref}={value}")
        if p["on_board"] and not props.get("Footprint", "").strip():
            errors.append(f"{where}: no footprint")
        if p["in_bom"] and pre not in NO_MPN_PREFIXES and not mpn_of(props):
            warnings.append(f"{where}: no MPN / supplier part number field")
        ds = props.get("Datasheet", "").strip()
        if p["in_bom"] and (not ds or ds == "~"):
            no_datasheet += 1

    if off_series:
        warnings.append("values not on the E-series (check, or explain in a note): " + ", ".join(off_series[:15]))
    if no_datasheet:
        infos.append(f"{no_datasheet} part(s) without a datasheet link")
    counts = Counter(prefix_of(p["ref"]) for p in real if not p["ref"].endswith("?"))
    unique = len({p["ref"] for p in real})
    dnp = len({p["ref"] for p in real if p["dnp"]})
    infos.append(f"{len(files)} sheet file(s), {unique} parts ({dnp} DNP): " +
                 ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))

    print(f"Checking: {path}")
    for label, items in (("ERROR", errors), ("WARN ", warnings), ("INFO ", infos)):
        for line in items:
            print(f"  {label}  {line}")
    print()
    print(f"Result: {len(errors)} error(s), {len(warnings)} warning(s).")
    print("Also run the tool's ERC and the review checklist (references/review-and-erc.md).")
    return 1 if errors else 0


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    return check(sys.argv[1])


if __name__ == "__main__":
    sys.exit(main())
