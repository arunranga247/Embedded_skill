#!/usr/bin/env python3
"""
Check a folder or zip of PCB manufacturing files before ordering.

What it checks:
  - Gerber layers present: copper top/bottom (+ inner), solder mask, silkscreen,
    paste, board outline. Layers are found from Gerber X2 attributes
    (%TF.FileFunction) first, then from common file names (KiCad, Altium/Protel, Eagle).
  - Gerber files use X2 attributes and are complete (end with M02*).
  - Drill files (Excellon) present, plated (PTH) and non-plated (NPTH).
  - BOM and pick-and-place (CPL) CSV files: required columns, quantity matches
    designators, every placed designator is in the BOM.
  - Fab notes and IPC-D-356 netlist present.

It does NOT replace looking at the Gerbers in a Gerber viewer.

Usage:
    python check_fab_outputs.py path/to/release_folder
    python check_fab_outputs.py path/to/board_fab.zip

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad input.
Standard library only.
"""

import csv
import io
import os
import re
import sys
import zipfile

# ---------------------------------------------------------------------------
# Layer names used in the report
# ---------------------------------------------------------------------------
CU_TOP, CU_BOT, CU_IN = "copper top", "copper bottom", "copper inner"
MASK_TOP, MASK_BOT = "solder mask top", "solder mask bottom"
SILK_TOP, SILK_BOT = "silkscreen top", "silkscreen bottom"
PASTE_TOP, PASTE_BOT = "paste top", "paste bottom"
OUTLINE = "board outline"
DRILL_PTH, DRILL_NPTH, DRILL_ANY = "drill plated (PTH)", "drill non-plated (NPTH)", "drill (plated/non-plated not stated)"
OTHER = "other gerber"

REQUIRED = [CU_TOP, CU_BOT, MASK_TOP, MASK_BOT, OUTLINE]

# File extensions -> layer (Altium/Protel, EasyEDA, Eagle CAM styles)
EXT_LAYER = {
    ".gtl": CU_TOP, ".gbl": CU_BOT, ".cmp": CU_TOP, ".sol": CU_BOT,
    ".gts": MASK_TOP, ".gbs": MASK_BOT, ".stc": MASK_TOP, ".sts": MASK_BOT,
    ".gto": SILK_TOP, ".gbo": SILK_BOT, ".plc": SILK_TOP, ".pls": SILK_BOT,
    ".gtp": PASTE_TOP, ".gbp": PASTE_BOT, ".crc": PASTE_TOP, ".crs": PASTE_BOT,
    ".gko": OUTLINE, ".gm1": OUTLINE, ".gml": OUTLINE, ".gm": OUTLINE, ".dim": OUTLINE,
}
INNER_EXT = re.compile(r"^\.(g\d{1,2}|gp\d{1,2}|g\d{1,2}l|ly\d{1,2})$")   # .g1 .g2 .gp1 ...
DRILL_EXT = {".drl", ".xln", ".exc", ".drd", ".ncd", ".tap"}

# KiCad-style names inside the file name -> layer
NAME_TOKENS = [
    (re.compile(r"f[._]cu"), CU_TOP), (re.compile(r"b[._]cu"), CU_BOT),
    (re.compile(r"in\d+[._]cu"), CU_IN),
    (re.compile(r"f[._]mask"), MASK_TOP), (re.compile(r"b[._]mask"), MASK_BOT),
    (re.compile(r"f[._]silk"), SILK_TOP), (re.compile(r"b[._]silk"), SILK_BOT),
    (re.compile(r"f[._]paste"), PASTE_TOP), (re.compile(r"b[._]paste"), PASTE_BOT),
    (re.compile(r"edge[._]cuts|outline|profile"), OUTLINE),
]

# CSV column names accepted for each meaning (lower case, compared after stripping)
COL = {
    "designator": ["designator", "designators", "reference", "references", "ref", "refdes", "ref des", "part reference"],
    "value": ["value", "val", "comment"],
    "footprint": ["footprint", "package", "case", "pattern"],
    "quantity": ["qty", "quantity", "qnty"],
    "part_number": ["mpn", "manufacturer part number", "mfr part number", "mfr. part #", "mfr part #",
                    "manufacturer_part_number", "part number", "lcsc part #", "lcsc part number", "lcsc",
                    "supplier part number", "supplier pn", "jlcpcb part #"],
    "x": ["mid x", "posx", "pos x", "x", "center-x(mm)", "center-x", "center x", "ref x"],
    "y": ["mid y", "posy", "pos y", "y", "center-y(mm)", "center-y", "center y", "ref y"],
    "side": ["layer", "side", "tb", "top/bottom"],
    "rotation": ["rotation", "rot", "angle"],
}


class Report:
    """Collects OK / WARN / ERROR lines and prints them grouped."""

    def __init__(self):
        self.lines = []
        self.errors = 0
        self.warnings = 0

    def ok(self, msg):
        self.lines.append("  OK     " + msg)

    def info(self, msg):
        self.lines.append("  INFO   " + msg)

    def warn(self, msg):
        self.warnings += 1
        self.lines.append("  WARN   " + msg)

    def error(self, msg):
        self.errors += 1
        self.lines.append("  ERROR  " + msg)

    def section(self, title):
        self.lines.append("")
        self.lines.append(title)
        self.lines.append("-" * len(title))


# ---------------------------------------------------------------------------
# Reading files from a folder or a zip (nothing is extracted to disk)
# ---------------------------------------------------------------------------
def list_files(path):
    """Return a list of (name, read_function) for every file in a folder or zip."""
    files = []
    if os.path.isdir(path):
        for root, _dirs, names in os.walk(path):
            for n in names:
                full = os.path.join(root, n)
                rel = os.path.relpath(full, path)
                files.append((rel, lambda f=full: open(f, "rb").read()))
    elif zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        for info in z.infolist():
            if not info.is_dir():
                files.append((info.filename, lambda i=info: z.read(i)))
    else:
        return None
    return files


def as_text(data):
    return data.decode("utf-8-sig", errors="replace")


# ---------------------------------------------------------------------------
# Gerber and drill classification
# ---------------------------------------------------------------------------
def x2_function(text):
    """Return the Gerber X2 / Excellon-comment FileFunction value, or None."""
    m = re.search(r"%TF\.FileFunction,([^*%]+)\*%", text)          # Gerber X2
    if not m:
        m = re.search(r"#@!\s*TF\.FileFunction,([^\r\n*]+)", text)  # X2 attribute in a comment
    return m.group(1).strip() if m else None


def layer_from_x2(func):
    parts = [p.strip().lower() for p in func.split(",")]
    kind = parts[0]
    side = parts[-1] if len(parts) > 1 else ""
    if kind == "copper":
        return {"top": CU_TOP, "bot": CU_BOT}.get(side, CU_IN)
    if kind == "soldermask":
        return MASK_TOP if side == "top" else MASK_BOT
    if kind == "legend":
        return SILK_TOP if side == "top" else SILK_BOT
    if kind == "paste":
        return PASTE_TOP if side == "top" else PASTE_BOT
    if kind == "profile":
        return OUTLINE
    if kind == "plated":
        return DRILL_PTH
    if kind == "nonplated":
        return DRILL_NPTH
    return OTHER


def copper_number(func):
    """'Copper,L2,Inr' -> 2, else None."""
    m = re.match(r"\s*copper\s*,\s*l(\d+)", func, re.I)
    return int(m.group(1)) if m else None


def is_gerber(name, text):
    ext = os.path.splitext(name)[1].lower()
    if ext in EXT_LAYER or INNER_EXT.match(ext) or ext in (".gbr", ".ger", ".pho", ".art"):
        return True
    return text.lstrip().startswith(("%FS", "%MO", "G04", "%TF")) and "%FS" in text[:5000]


def is_drill(name, text):
    ext = os.path.splitext(name)[1].lower()
    head = text[:2000].lstrip()
    return ext in DRILL_EXT or head.startswith("M48") or ("M48" in head[:200] and "T01" in text)


def drill_kind(name, text):
    func = x2_function(text[:3000])
    if func:
        layer = layer_from_x2(func)
        if layer in (DRILL_PTH, DRILL_NPTH):
            return layer
    low = name.lower().replace("_", "").replace("-", "")
    if "npth" in low or "nonplated" in low:
        return DRILL_NPTH
    if "pth" in low or "plated" in low:
        return DRILL_PTH
    return DRILL_ANY


def gerber_layer(name, text):
    func = x2_function(text[:5000])
    if func:
        return layer_from_x2(func), func
    low = os.path.basename(name).lower()
    ext = os.path.splitext(low)[1]
    if ext in EXT_LAYER:
        return EXT_LAYER[ext], None
    if INNER_EXT.match(ext):
        return CU_IN, None
    for pattern, layer in NAME_TOKENS:
        if pattern.search(low):
            return layer, None
    return OTHER, None


# ---------------------------------------------------------------------------
# CSV helpers (BOM and placement)
# ---------------------------------------------------------------------------
def read_csv(text):
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    return rows


def find_columns(header):
    """Map meaning -> column index using the accepted names in COL."""
    norm = [h.strip().strip('"').lower() for h in header]
    found = {}
    for meaning, names in COL.items():
        for i, h in enumerate(norm):
            if h in names:
                found[meaning] = i
                break
    return found


def split_designators(cell):
    """'R1, R2 R5-R7' -> ['R1', 'R2', 'R5', 'R6', 'R7']"""
    out = []
    for token in re.split(r"[,;\s]+", cell.strip()):
        if not token:
            continue
        m = re.match(r"^([A-Za-z_]+)(\d+)-\1?(\d+)$", token)
        if m and int(m.group(3)) >= int(m.group(2)) and int(m.group(3)) - int(m.group(2)) < 1000:
            out += [f"{m.group(1)}{n}" for n in range(int(m.group(2)), int(m.group(3)) + 1)]
        else:
            out.append(token)
    return out


def header_row(rows, must_have):
    """Some exports put title lines above the header: find the first row with the key column."""
    for i, row in enumerate(rows[:10]):
        cols = find_columns(row)
        if must_have in cols:
            return i, cols
    return None, {}


def check_bom(name, text, rep):
    rows = read_csv(text)
    idx, cols = header_row(rows, "designator")
    if idx is None:
        rep.error(f"{name}: no designator / reference column found in the first rows")
        return set()
    for need in ("value", "footprint", "part_number"):
        if need not in cols:
            label = {"part_number": "MPN / supplier part number"}.get(need, need)
            (rep.error if need == "part_number" else rep.warn)(f"{name}: no '{label}' column")
    designators = set()
    bad_qty = []
    for row in rows[idx + 1:]:
        if cols["designator"] >= len(row):
            continue
        refs = split_designators(row[cols["designator"]])
        designators.update(refs)
        if "quantity" in cols and cols["quantity"] < len(row):
            q = row[cols["quantity"]].strip()
            if q.isdigit() and int(q) != len(refs):
                bad_qty.append(f"{','.join(refs[:3])}{'...' if len(refs) > 3 else ''} (qty {q}, {len(refs)} designators)")
        if "part_number" in cols and cols["part_number"] < len(row) and not row[cols["part_number"]].strip():
            rep.warn(f"{name}: line for {','.join(refs[:4])} has no part number (fine only if DNP or hand-fitted)")
    if bad_qty:
        rep.error(f"{name}: quantity does not match designators: " + "; ".join(bad_qty[:5]))
    rep.ok(f"{name}: BOM with {len(rows) - idx - 1} lines, {len(designators)} designators")
    return designators


def check_cpl(name, text, rep):
    rows = read_csv(text)
    idx, cols = header_row(rows, "designator")
    if idx is None:
        rep.error(f"{name}: no designator / reference column found in the first rows")
        return set()
    missing = [m for m in ("x", "y", "side", "rotation") if m not in cols]
    if missing:
        rep.error(f"{name}: missing column(s): {', '.join(missing)}")
    refs = set()
    for row in rows[idx + 1:]:
        if cols["designator"] < len(row) and row[cols["designator"]].strip():
            refs.add(row[cols["designator"]].strip())
    rep.ok(f"{name}: placement file with {len(refs)} parts")
    rep.info(f"{name}: rotation conventions differ between tools; check every polarised part in the assembler's preview")
    return refs


def looks_like(name, words):
    low = os.path.basename(name).lower()
    return any(w in low for w in words)


# ---------------------------------------------------------------------------
# Main check
# ---------------------------------------------------------------------------
def check(path):
    files = list_files(path)
    if files is None:
        print(f"Not a folder or zip file: {path}")
        return 2
    rep = Report()
    layers = {}          # layer -> [file names]
    copper_numbers = []
    no_x2 = []
    truncated = []
    drills = {}
    bom_files, cpl_files = [], []
    netlist = notes = False

    for name, read in sorted(files):
        ext = os.path.splitext(name)[1].lower()
        if ext in (".zip", ".pdf", ".step", ".stp", ".png", ".jpg", ".jpeg", ".svg", ".wrl", ".xlsx", ".xls"):
            continue
        text = as_text(read())
        if ext in (".ipc", ".d356") or "IPC-D-356" in text[:500] or text.startswith("P  JOB"):
            netlist = True
            continue
        if ext in (".csv", ".tsv"):
            if looks_like(name, ("bom", "bill", "parts")):
                bom_files.append((name, text))
            elif looks_like(name, ("pos", "cpl", "centroid", "placement", "pick", "xy", "top-pos", "bottom-pos")):
                cpl_files.append((name, text))
            else:
                rep.info(f"{name}: CSV file not recognised as BOM or placement (name it *bom*.csv or *pos*/*cpl*.csv)")
            continue
        if looks_like(name, ("readme", "fab_notes", "fabnotes", "fabrication")) and ext in (".txt", ".md", ""):
            notes = True
            continue
        if is_drill(name, text):
            kind = drill_kind(name, text)
            drills.setdefault(kind, []).append(name)
            continue
        if is_gerber(name, text):
            layer, func = gerber_layer(name, text)
            layers.setdefault(layer, []).append(name)
            if func is None:
                no_x2.append(name)
            elif layer in (CU_TOP, CU_BOT, CU_IN):
                n = copper_number(func)
                if n:
                    copper_numbers.append(n)
            if "M02*" not in text[-200:]:
                truncated.append(name)

    # --- Gerber layers ---
    rep.section("Gerber layers")
    for layer in REQUIRED:
        if layer in layers:
            rep.ok(f"{layer}: {', '.join(layers[layer])}")
        else:
            rep.error(f"{layer}: MISSING")
    for layer in (SILK_TOP, SILK_BOT, PASTE_TOP, PASTE_BOT):
        if layer in layers:
            rep.ok(f"{layer}: {', '.join(layers[layer])}")
    if SILK_TOP not in layers:
        rep.warn("silkscreen top: missing (no labels, polarity or pin-1 marks on the board)")
    inner = layers.get(CU_IN, [])
    if inner:
        rep.ok(f"copper inner: {len(inner)} file(s): {', '.join(inner)}")
    total_cu = (CU_TOP in layers) + (CU_BOT in layers) + len(inner)
    rep.info(f"copper layers found: {total_cu}")
    if total_cu > 2 and total_cu % 2:
        rep.warn("odd number of copper layers: check that no inner layer is missing")
    if copper_numbers:
        expected = set(range(1, max(copper_numbers) + 1))
        gap = sorted(expected - set(copper_numbers))
        if gap:
            rep.error(f"copper layer numbers missing in X2 attributes: L{', L'.join(map(str, gap))}")
    for layer, names in layers.items():
        if layer not in (CU_IN, OTHER) and len(names) > 1:
            rep.warn(f"{layer}: more than one file ({', '.join(names)}) - remove old files")
    if OTHER in layers:
        rep.info(f"other gerber files (drill maps, fab/assembly layers): {', '.join(layers[OTHER])}")
    if no_x2:
        rep.warn(f"no Gerber X2 attributes (layer found from file name only): {', '.join(no_x2)}")
    elif layers:
        rep.ok("all Gerber files carry X2 attributes")
    if truncated:
        rep.error(f"file does not end with M02* (incomplete or damaged): {', '.join(truncated)}")

    # --- Drill ---
    rep.section("Drill files (Excellon)")
    if not drills:
        rep.error("no drill file found")
    for kind, names in drills.items():
        rep.ok(f"{kind}: {', '.join(names)}")
    if DRILL_ANY in drills and DRILL_PTH not in drills:
        rep.warn("could not tell plated from non-plated holes: export PTH and NPTH separately, or state it in the fab notes")
    if DRILL_PTH in drills and DRILL_NPTH not in drills:
        rep.info("no NPTH file: fine only if the board has no non-plated holes (mounting holes, pegs)")

    # --- Assembly ---
    rep.section("Assembly files (BOM / placement)")
    bom_refs, cpl_refs = set(), set()
    for name, text in bom_files:
        bom_refs |= check_bom(name, text, rep)
    for name, text in cpl_files:
        cpl_refs |= check_cpl(name, text, rep)
    if not bom_files and not cpl_files:
        rep.info("no BOM or placement file (needed only for factory assembly)")
    elif cpl_files and not bom_files:
        rep.warn("placement file without a BOM")
    elif bom_files and not cpl_files:
        rep.warn("BOM without a placement file (needed for machine assembly)")
    if bom_refs and cpl_refs:
        not_in_bom = sorted(cpl_refs - bom_refs)
        if not_in_bom:
            rep.error(f"placed parts missing from the BOM: {', '.join(not_in_bom[:20])}")
        else:
            rep.ok("every placed part is in the BOM")
    if (bom_files or cpl_files) and PASTE_TOP not in layers and PASTE_BOT not in layers:
        rep.warn("assembly files present but no paste layer (the stencil is made from it)")

    # --- Documents ---
    rep.section("Fab notes and netlist")
    (rep.ok if notes else rep.warn)("fab notes (README / fab_notes.txt)" + ("" if notes else ": missing - write layers, thickness, finish, copper, class"))
    (rep.ok if netlist else rep.info)("IPC-D-356 netlist" + ("" if netlist else ": not included (lets the factory test against your design)"))

    print(f"Checking: {path}")
    print("\n".join(rep.lines))
    print()
    print(f"Result: {rep.errors} error(s), {rep.warnings} warning(s).")
    if rep.errors == 0:
        print("Next: open every layer in a Gerber viewer before ordering.")
    return 1 if rep.errors else 0


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    return check(sys.argv[1])


if __name__ == "__main__":
    sys.exit(main())
