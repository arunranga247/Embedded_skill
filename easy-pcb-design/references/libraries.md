# Symbols, footprints and 3D models from standard libraries

Drawing every footprint by hand is slow and error-prone. Using standard library files from
trusted sources is faster and usually better, **as long as each one is checked against the
datasheet**. A wrong footprint is the most expensive mistake on a first board.

Contents
1. Where to get parts, in order of trust
2. Verification checklist (every footprint, every time)
3. Project-local library
4. Naming
5. Symbols
6. 3D models
7. Fields every part should carry

---

## 1. Where to get parts, in order of trust

| Source | Notes |
|---|---|
| 1. The EDA tool's official library (KiCad official libraries, Altium/EasyEDA built-in) | Reviewed by maintainers, follows IPC-7351 naming; best for generic parts (resistors, capacitors, SOIC, QFN, standard connectors) |
| 2. The part manufacturer's own CAD files | Linked from the product page (often via Ultra Librarian or SamacSys); matches their recommended land pattern |
| 3. Library services: Ultra Librarian, SnapEDA, SamacSys / Component Search Engine | Exports for most EDA tools; quality varies, so verify carefully |
| 4. Assembler / distributor libraries (for example LCSC / EasyEDA parts for JLCPCB assembly) | Matches the exact stocked part number; check pin-1 and rotation for assembly |
| 5. Drawing your own with the tool's footprint wizard | When nothing trusted exists; follow the datasheet's recommended land pattern or IPC-7351 |

Prefer exact matches: same manufacturer part number and package variant (packages with the same
name can differ: SOT-23-5 pinouts differ between manufacturers; "SOT-223" vs "SOT-223-3"; QFN
exposed-pad sizes vary).

## 2. Verification checklist

Do this for every footprint that did not come from the official library, and for every
connector, module, power part and anything with an exposed pad:

- [ ] **Pin 1** location and marking match the datasheet (top view vs bottom view drawings!).
- [ ] **Pin numbering and mapping**: symbol pin numbers match footprint pad numbers, and the
      symbol's pin names match the datasheet (especially transistors, MOSFETs, regulators,
      connectors and modules, where orders vary).
- [ ] **Pad size and pitch** match the datasheet's recommended land pattern (measure pitch, row
      spacing, pad length/width).
- [ ] **Exposed / thermal pad** size, paste reduction (windowpane pattern, ~50-70% coverage) and
      thermal vias as recommended.
- [ ] **Courtyard** (keep-out around the part) present; **silkscreen** outline does not sit on pads.
- [ ] **Through-hole**: drill = lead diameter + 0.2-0.3 mm; pad gives enough annular ring.
- [ ] **Mechanical**: connector body, latch and mating clearance; mounting pegs drilled correctly
      (plated or not as the datasheet says).
- [ ] **3D model** sits correctly on the footprint (rotation, height, pin 1).
- [ ] **Polarity**: diode cathode, capacitor +, LED marking match the physical part.
- [ ] **Print test**: print the layout at 1:1 scale and place the real part (or its drawing) on
      the paper for connectors and unusual parts.

Record the check in the part's fields (`Verified: 2026-12-04, datasheet rev C, by AR`).

## 3. Project-local library

Copy every symbol, footprint and 3D model the project uses into the project folder:

```
hardware/<board>/
├── <board>.kicad_pro / .kicad_sch / .kicad_pcb
└── lib/
    ├── <board>.kicad_sym          project symbols
    ├── <board>.pretty/            project footprints (*.kicad_mod)
    └── 3d/                        STEP / WRL models
```

Why: the board must open identically on another computer, years later, even if global libraries
change or the download site disappears. Point the project's library tables at these folders
using a relative path (for example `${KIPRJMOD}/lib/...` in KiCad).

## 4. Naming

- Footprints: IPC-7351 style names (see `standards.md` section 7) or the official library's names,
  never "my_new_part_final".
- Custom footprints: `<Package>_<Manufacturer>_<MPN>` (for example `Conn_Phoenix_1757255`),
  so the name says exactly what it is.
- Symbols: the MPN or a generic name plus fields (`LM2596S-5.0`, or `R` with value `10k`).
- Keep metric vs imperial chip size names explicit (`0603 (1608 metric)`).

## 5. Symbols

- Pins grouped by function (power top, ground bottom, inputs left, outputs right), not by package
  order, so the schematic reads well.
- Pin names as in the datasheet; hidden power pins avoided (they cause invisible connections).
- Multi-unit parts (dual op-amps, relay coil + contacts) split into units placed where they work.
- Power symbols with clear names (`+24V_IN`, `+5V`, `+3V3`, `GND`, `GND_ISO`).

## 6. 3D models

- STEP models from the manufacturer are the most accurate; generic models are fine for passives.
- Check the enclosure fit with the board's STEP export: connector openings, tall capacitors, relay
  heights, lid clearance, screw bosses.

## 7. Fields every part should carry

| Field | Example | Why |
|---|---|---|
| Reference | R12 | Designator on board and BOM |
| Value | 10k 1% 0603 | Readable on the schematic |
| Footprint | Resistor_SMD:R_0603_1608Metric | Links to the layout |
| MPN | RC0603FR-0710KL | The exact part to buy |
| Manufacturer | Yageo | With MPN, identifies the part uniquely |
| Supplier PN | LCSC "C" number or distributor part number | For ordering / factory assembly |
| Alternate | (optional) second-source MPN | When the first one is out of stock |
| DNP | yes/no | Footprint present but not fitted |
| Datasheet | URL | One click to the source |
| Verified | date, datasheet revision, initials | Footprint check record |

These fields feed the BOM automatically; filling them during schematic entry saves a day before
ordering.
