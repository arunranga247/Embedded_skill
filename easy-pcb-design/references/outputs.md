# Manufacturing files, export and git

The factory builds exactly what the files say, not what the design meant. This file lists the
standard file set, how to name and check it, a fab-notes template, KiCad command-line export,
and how to keep hardware projects tidy in git.

Contents
1. The standard file set
2. Folder layout of a release
3. Fab notes template
4. BOM columns
5. Pick-and-place (CPL / centroid) columns
6. Exporting with KiCad's command line
7. Checking the files before ordering
8. Hardware project layout in git
9. .gitignore for KiCad
10. Revisions and releases

---

## 1. The standard file set

| File | Format | Needed for |
|---|---|---|
| Copper layers (top, inner, bottom) | Gerber X2 | Bare board |
| Solder mask top / bottom | Gerber X2 | Bare board |
| Silkscreen top / bottom | Gerber X2 | Bare board |
| Board outline (and internal cut-outs, slots) | Gerber X2 (one profile file) | Bare board |
| Solder paste top / bottom | Gerber X2 | Stencil / assembly |
| Drill: plated holes (PTH) | Excellon | Bare board |
| Drill: non-plated holes (NPTH) | Excellon | Bare board |
| Drill map | PDF or Gerber | Checking |
| Netlist | IPC-D-356 | Electrical test |
| Fab notes | `README_FAB.txt` / PDF | Bare board |
| BOM | CSV / XLSX | Assembly |
| Pick-and-place | CSV | Machine assembly |
| Assembly drawing top / bottom | PDF | Assembly, hand assembly, inspection |
| Schematic | PDF | Review, service |
| 3D model | STEP | Enclosure fit |
| Optional single-file data | IPC-2581 or ODB++ | Factories that accept it |

Use Gerber **X2** (with attributes) when the tool offers it: each file states its own layer
function, so the factory cannot mix up layers.

## 2. Folder layout of a release

```
PUMP-MON_v1.2_2026-12-04/
├── fab/                 Gerbers + drill + netlist + README_FAB.txt   (zip this for the board factory)
├── assembly/            bom.csv, positions.csv, assembly_top.pdf, assembly_bottom.pdf
├── docs/                schematic.pdf, block_diagram.pdf, bringup.md
└── 3d/                  board.step
```

Name zips with board, revision and date: `PUMP-MON_v1.2_fab.zip`. Never send a zip called
`gerber.zip` - after three revisions nobody knows which is which.

## 3. Fab notes template

```
BOARD:        PUMP-MON          REVISION: 1.2          DATE: 2026-12-04
LAYERS:       4   Stackup: L1 signal / L2 GND / L3 power / L4 signal
MATERIAL:     FR-4, Tg 150 C or higher, UL 94 V-0
THICKNESS:    1.6 mm +/- 10%
COPPER:       1 oz (35 um) outer, 0.5 oz inner
FINISH:       ENIG (lead-free)              SOLDER MASK: green, both sides
SILKSCREEN:   white, both sides
MIN TRACK / SPACE: 0.15 / 0.15 mm          MIN DRILL: 0.30 mm
IMPEDANCE:    50 ohm single-ended on L1 net ANT_RF (coplanar with ground, see stackup);
              90 ohm differential on USB_D+/USB_D-          (write "none" if not needed)
QUALITY:      Fabricate to IPC-6012 Class 2, inspect to IPC-A-600 Class 2
TEST:         100% electrical test against the included IPC-D-356 netlist
OUTLINE:      Board outline in the Edge/Profile Gerber, size 100.0 x 80.0 mm
SLOTS:        Milled slots shown in the outline file (do not drill as round holes)
PANEL:        Factory panelisation allowed / Supplied as panel (see panel drawing)
MARKING:      Factory may add order number on bottom silkscreen inside the box "ORDER ID"
FILES:        list every file name in the zip
CONTACT:      name, phone, email for questions
```

## 4. BOM columns

| Column | Example | Notes |
|---|---|---|
| Designator | R1, R5, R12 | Group identical parts in one line |
| Quantity | 3 | Must equal the number of designators |
| Value | 10k 1% | |
| Footprint / package | 0603 (1608 metric) | Say imperial or metric |
| Manufacturer | Yageo | |
| MPN | RC0603FR-0710KL | Exact orderable part number |
| Supplier part number | LCSC / distributor number | Required by most assembly services |
| Alternate MPN | | Second source |
| DNP | yes | Do not place; keep the line so it is clearly intentional |
| Notes | "Polarised", "hand solder after reflow" | Anything the assembler must know |

Sort by designator letter then number. Include mechanical items (screws, standoffs, jumpers
fitted, labels) in a separate section so nothing is forgotten.

## 5. Pick-and-place (CPL / centroid) columns

| Designator | Mid X | Mid Y | Layer | Rotation |
|---|---|---|---|---|
| U1 | 45.20 mm | 30.10 mm | Top | 90 |

- Units in mm, with the origin stated (board lower-left corner or an auxiliary origin).
- Rotation conventions differ between tools and assemblers: after the factory's preview
  (most assembly services show a picture of each placed part), check pin 1 / polarity of every
  IC, diode, LED, electrolytic capacitor and connector, and correct rotations in the CPL
  (or in a per-part rotation offset field) before confirming the order.
- Only SMD parts that the machine places; leave through-hole parts out unless the factory places them.

## 6. Exporting with KiCad's command line

KiCad 8 and later include `kicad-cli`, so the whole release can be produced by one script the
same way every time. Options differ slightly by version: check with `kicad-cli <command> --help`.

```
B=board                                   # file name without extension
OUT=release/PUMP-MON_v1.2

kicad-cli sch erc  --output $OUT/erc.rpt  $B.kicad_sch
kicad-cli pcb drc  --output $OUT/drc.rpt  --exit-code-violations  $B.kicad_pcb

kicad-cli pcb export gerbers --board-plot-params --output $OUT/fab/  $B.kicad_pcb
kicad-cli pcb export drill   --output $OUT/fab/ --format excellon --excellon-separate-th \
                             --generate-map --map-format pdf  $B.kicad_pcb
kicad-cli pcb export ipc2581 --output $OUT/fab/$B.xml  $B.kicad_pcb        # optional

kicad-cli pcb export pos  --output $OUT/assembly/positions.csv --format csv --units mm \
                          --side both  $B.kicad_pcb
kicad-cli sch export bom  --output $OUT/assembly/bom.csv  $B.kicad_sch

kicad-cli sch export pdf  --output $OUT/docs/schematic.pdf  $B.kicad_sch
kicad-cli pcb export pdf  --layers F.Fab,Edge.Cuts --output $OUT/assembly/assembly_top.pdf  $B.kicad_pcb
kicad-cli pcb export step --output $OUT/3d/$B.step  $B.kicad_pcb
```

`--board-plot-params` uses the Gerber settings saved in the board (set them once in the Plot
dialog: Gerber X2 on, "subtract soldermask from silkscreen" on, layers selected). Save the script
in `tools/` and commit it.

## 7. Checking the files before ordering

1. Run `python scripts/check_fab_outputs.py <release folder or fab zip>`: it reports missing
   layers, missing drill files, Gerbers without X2 attributes, BOM / placement column problems,
   and designators in the placement file that are not in the BOM.
2. Open the Gerbers in a separate Gerber viewer (KiCad GerbView, or the factory's online viewer)
   and look at every layer: outline closed, slots present, no silkscreen on pads, mask openings on
   all pads, text readable, copper pours connected, nothing outside the outline.
3. Compare drill sizes and counts with the drill map.
4. In the factory's assembly preview, check rotation and polarity of every part (section 5).
5. Archive exactly the files sent, with the order number, in the release.

## 8. Hardware project layout in git

```
<project>/
├── README.md             what the board is, photo/3D view, block diagram, how to order
├── CHANGELOG.md          per revision: what changed and why
├── docs/                 requirements.md, block_diagram, calculations, bringup.md, test reports
├── hardware/
│   └── <board>/          KiCad project + lib/ (project-local symbols, footprints, 3D)
├── tools/                export script, checker
├── firmware/             (if the same repository holds the firmware)
└── .gitignore  .gitattributes
```

- Commit design sources (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, library tables, `lib/`) - they are
  text files, so git shows what changed.
- Release outputs (Gerber zips, BOM, PDFs) go to the repository's **Releases** page attached to a
  tag, not into every commit.
- Commit messages in plain words: `fix: swap UART TX/RX at J4 (bodge on v1.1)`,
  `feat: add RS-485 termination jumper`. No assistant or tool names in messages or files.

## 9. .gitignore for KiCad

```gitignore
# KiCad backups, locks and local state
*-backups/
_autosave-*
*.lck
~*.lck
fp-info-cache
*.kicad_prl
*.bak
*.bck
\#auto_saved_files\#

# Older KiCad (5) caches
*-cache.lib
*.sch-bak

# Generated outputs (attach to Releases instead)
release/
out/
production/
*.zip
```

`*.kicad_prl` holds only local view settings (open layers, zoom), so each person keeps their own.

## 10. Revisions and releases

- Revision on the silkscreen, in the title block, in the file names and as a git tag (`v1.2`).
- **Minor** revision (v1.1 -> v1.2): small fixes, same board outline and connectors.
  **Major** (v1 -> v2): new layout, changed connectors, or not interchangeable.
- Each revision's `CHANGELOG.md` entry lists the problems found on the previous revision (with the
  bodge used) and what changed.
- Never re-use a revision number for different files: if anything changes after ordering, it is a
  new revision.
