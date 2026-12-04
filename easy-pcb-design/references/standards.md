# Standards: what they say and how to use them

Industry standards turn "experience" into numbers anyone can check. This file lists the ones a
normal electronics board needs, the key numbers, and where to get the full text. Numbers here
are for design guidance; for products, confirm against the current edition of the standard and
the factory's capability page.

Contents
1. Which standard covers what
2. Electrical spacing (IPC-2221)
3. Mains and touch safety (IEC 62368-1 / IEC 60664-1)
4. Trace width for current (IPC-2221 / IPC-2152)
5. Vias
6. Board and assembly classes (IPC-6012, IPC-A-600, IPC-A-610)
7. Land patterns and footprint names (IPC-7351)
8. EMC standards (what the tests are)
9. Manufacturing data formats
10. Where to get the documents

---

## 1. Which standard covers what

| Standard | Covers | Use it for |
|---|---|---|
| IPC-2221 | Generic PCB design | Conductor spacing for voltage, annular ring, hole sizes, general rules |
| IPC-2222 | Rigid organic boards (sectional to 2221) | Rigid FR-4 board specifics |
| IPC-2152 | Current-carrying capacity | Trace width / temperature rise (more accurate than the old 2221 chart) |
| IPC-7351 | Surface-mount land patterns | Footprint pad sizes and footprint naming |
| IPC-6012 | Qualification of rigid boards | Board class 1/2/3 written into fab notes |
| IPC-A-600 | Acceptability of bare boards | What the board factory must deliver |
| IPC-A-610 | Acceptability of assemblies | Solder joint quality, inspection |
| IPC J-STD-001 | Soldering requirements | Assembly process |
| IPC-2581 / ODB++ | Single-file manufacturing data | Alternative to Gerber + drill + BOM + placement |
| Gerber X2 (Ucamco) | Layer image format | Standard fab files |
| IEC 62368-1 | Safety of audio/video, IT and communication equipment | Mains insulation, creepage, clearance, fire, touch safety |
| IEC 60664-1 | Insulation coordination | Creepage / clearance basics, pollution degree, overvoltage category |
| IEC 61010-1 | Safety of measurement, control and lab equipment | Industrial controllers and instruments |
| IEC 61000-4-x | EMC immunity tests | ESD, fast transients, surge, conducted RF |
| CISPR 32 / CISPR 11 | EMC emissions | Radiated and conducted emission limits |
| RoHS (EU 2011/65) | Restricted substances | Lead-free parts and finish |
| UL 94 | Flammability of plastics | Board material rated V-0 |

## 2. Electrical spacing (IPC-2221)

Minimum spacing between conductors at different voltages (IPC-2221B, Table 6-1), in millimetres.
Voltage is the DC or peak AC difference between the two conductors.

| Voltage between conductors | B1 inner layers | B2 outer, uncoated (up to 3050 m altitude) | B4 outer, with solder mask / permanent coating | A6 outer, component leads uncoated |
|---|---|---|---|---|
| 0 - 15 V | 0.05 | 0.10 | 0.05 | 0.13 |
| 16 - 30 V | 0.05 | 0.10 | 0.05 | 0.25 |
| 31 - 50 V | 0.10 | 0.60 | 0.13 | 0.40 |
| 51 - 100 V | 0.10 | 0.60 | 0.13 | 0.50 |
| 101 - 150 V | 0.20 | 0.60 | 0.40 | 0.80 |
| 151 - 170 V | 0.20 | 1.25 | 0.40 | 0.80 |
| 171 - 250 V | 0.20 | 1.25 | 0.40 | 0.80 |
| 251 - 300 V | 0.20 | 1.25 | 0.40 | 0.80 |
| 301 - 500 V | 0.25 | 2.50 | 0.80 | 1.50 |

How to use:
- These are **functional** spacings (the board works and does not arc). They are **not** safety
  spacings for mains or for protecting people; section 3 applies there and needs much more.
- Use the B2 / A6 column for outer layers unless the board is conformally coated; solder mask
  alone is often not trusted as insulation for higher voltages.
- Low-voltage logic (3.3 V, 5 V, 24 V) is limited by the factory's minimum space, not by this
  table: 0.15 mm is a safe default.

## 3. Mains and touch safety

When a board has mains (230 V / 110 V AC) or any voltage that could be touched, product safety
standards apply (IEC 62368-1 for IT/communication equipment, IEC 61010-1 for measurement and
control). Key words:

- **Clearance** = shortest distance through air. **Creepage** = shortest distance along the
  board surface. Creepage is usually the bigger one.
- **Basic insulation** = one level of protection. **Reinforced insulation** = enough on its own to
  protect a person who can touch the low-voltage side (USB, buttons, metal case, RS-485 terminals).
- **Pollution degree 2** (normal indoor, occasional condensation) and **material group IIIb**
  (standard FR-4) are the usual assumptions; dirty, humid or outdoor sites need more.

Typical figures for 230 V mains, pollution degree 2, FR-4 (check the standard for your product,
altitude and overvoltage category):

| Between | Creepage | Clearance |
|---|---|---|
| Live and neutral (functional) | 2.5 mm | 1.5 - 2.0 mm |
| Mains and protective earth (basic) | 2.5 mm | 2.0 mm |
| Mains and touchable low voltage (reinforced) | 5.0 mm or more | 4.0 mm or more |

Good practice:
- Use a **certified isolated AC-DC module** (with its own safety approval) instead of designing
  the mains converter, and copy its datasheet spacing and fusing exactly.
- Keep at least **6 mm** between mains copper and any low-voltage copper, and add a **milled slot**
  (at least 1 mm wide) under optocouplers, relays and transformers to increase creepage.
- Fuse in the live wire close to the input, MOV after the fuse, and mark the area on the silkscreen
  with a lightning symbol and `DANGER: 230 V`.
- Relays switching mains: the coil side and contact side are separated by the relay's rated
  insulation; keep the same distance in copper on the board.
- In India, BIS publishes Indian versions of these standards (for example IS/IEC 62368-1).

## 4. Trace width for current

Run `python scripts/trace_width.py --current 2 --copper-oz 1 --rise 10` for any value.

Quick table, IPC-2221 formula, 1 oz (35 um) copper, 10 degC temperature rise:

| Current | Outer layer | Inner layer |
|---|---|---|
| 0.5 A | 0.12 mm | 0.30 mm |
| 1 A | 0.30 mm | 0.78 mm |
| 2 A | 0.78 mm | 2.0 mm |
| 3 A | 1.37 mm | 3.6 mm |
| 5 A | 2.77 mm | 7.2 mm |

- The IPC-2221 formula is the classic, simple method. **IPC-2152** (2009, more measurements) is
  more accurate and depends on board thickness, planes nearby and copper area; use an IPC-2152
  calculator (KiCad's calculator, Saturn PCB Toolkit, or the factory's) for final widths of power
  traces.
- Add margin for hot enclosures; use a copper pour (zone) instead of a trace for currents above
  about 3 A; 2 oz copper halves the width needed.
- Short high-current paths (relay contacts, motor, heater) also need wide pads and several vias.

## 5. Vias

- Standard via: 0.3 mm drill / 0.6 mm pad. Carries roughly 0.5 - 1 A; use **at least two vias per
  ampere** on power paths, and several in parallel for ground connections of regulators.
- Annular ring (pad minus hole, per side) at least 0.15 mm for low-cost factories (IPC Class 2
  needs a minimum after drilling tolerance; the factory rule already includes it).
- Vias in SMD pads ("via-in-pad") need filling and capping (extra cost) or they steal solder;
  otherwise keep vias just outside pads.
- Thermal vias under exposed pads (QFN, regulators): a grid of 0.3 mm vias, tented or plugged on
  the bottom so solder does not wick through.

## 6. Board and assembly classes

| Class | Meaning | Typical use |
|---|---|---|
| 1 | General electronic products | Toys, simple consumer items |
| 2 | Dedicated service products | Most industrial and commercial devices (default) |
| 3 | High reliability | Medical life support, aerospace, critical safety systems |

Write the class in the fab notes: "Fabricate to IPC-6012 Class 2, inspect to IPC-A-600 Class 2"
and for assembly "IPC-A-610 Class 2". Class 3 costs more and limits which factories can build it.

## 7. Land patterns and footprint names (IPC-7351)

- IPC-7351 gives pad sizes from the part's dimensions, with three density levels:
  **A** most material (hand soldering, rework), **B** nominal (default), **C** least (very dense boards).
- Its naming makes a footprint's size readable from its name, for example:
  - `RESC1608X55N` = chip resistor, 1.6 x 0.8 mm (0603 imperial), 0.55 mm high, nominal density
  - `SOIC127P600X175-8N` = SOIC, 1.27 mm pitch, 6.0 mm lead span, 1.75 mm high, 8 pins
  - `QFN50P500X500X100-33N` = QFN, 0.5 mm pitch, 5 x 5 mm body, 1.0 mm high, 32 pins + exposed pad
- **Imperial vs metric chip sizes:** 0603 imperial = 1608 metric; 0402 imperial = 1005 metric.
  Always say which one, because "0603" in metric is a much smaller part.
- The **manufacturer's recommended land pattern** in the datasheet wins over a generic pattern
  when they differ (especially for QFN, modules, connectors, power parts).

## 8. EMC standards (what the tests are)

| Test | Standard | What it simulates | Board design answer |
|---|---|---|---|
| ESD | IEC 61000-4-2 (often +/-4 kV contact, +/-8 kV air) | A person touching connectors | TVS diodes at connectors, ground plane, series resistors |
| Fast transients (EFT/burst) | IEC 61000-4-4 | Relays and contactors switching nearby | Filtering at power input, opto-isolated inputs, good layout |
| Surge | IEC 61000-4-5 | Lightning / big load switching on long cables | TVS / MOV / GDT at entry, fuse, spacing |
| Conducted RF immunity | IEC 61000-4-6 | Radio noise on cables | Ferrites, filtering, short return paths |
| Emissions | CISPR 32 (IT) / CISPR 11 (industrial) | Noise the board sends out | Solid ground plane, slow edges, filtered cables, small loops |

Industrial products usually use the generic IEC 61000-6-2 (immunity) and IEC 61000-6-4
(emissions) levels.

## 9. Manufacturing data formats

| Format | What | Notes |
|---|---|---|
| Gerber X2 (RS-274X with attributes) | One file per layer image | Preferred. X2 attributes tell the factory which layer each file is |
| Gerber RS-274X (X1) | Older layer images | Accepted everywhere; layer names then come from file names |
| Excellon | Drill holes | Separate PTH (plated) and NPTH (non-plated) files |
| IPC-D-356 | Netlist | Lets the factory electrically test against your design |
| IPC-2581 / ODB++ | Everything in one structured file/archive | Fewer misunderstandings; ask if the factory accepts it |
| BOM (CSV / XLSX) | Parts list | Designators, quantity, value, footprint, MPN, supplier part number |
| Pick-and-place (CPL / centroid) | Part positions | Designator, X, Y, side, rotation |
| STEP | 3D model of the board | Enclosure fit check |

## 10. Where to get the documents

- IPC standards: shop.ipc.org (paid; many companies and colleges have copies). Free summaries and
  calculators exist, but use the real document for products.
- IEC standards: webstore.iec.ch (paid). In India, BIS equivalents via the BIS standards portal.
- Gerber format specification: ucamco.com (free download).
- IPC-2581: ipc2581.com (consortium site, free information).
- KiCad documentation (calculator, exporters, command-line): docs.kicad.org.
- Factory capability pages (minimum track, drill, annular ring, finishes): each factory's website,
  for example JLCPCB "PCB capabilities" and PCBWay "capabilities". Read them before setting rules.
