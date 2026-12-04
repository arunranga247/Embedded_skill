# Schematic standards: what they say and how to use them

Standards make a schematic readable by anyone, anywhere, without a phone call to the designer.
This file lists the standards for electronic diagrams, the key rules from each, and where to
get the full text. Use the current edition for products; the tables here are for daily design.

Contents
1. Which standard covers what
2. Symbols: IEC 60617 or IEEE 315
3. Reference designators
4. Component values: IEC 60062 codes
5. Standard values: IEC 60063 E-series
6. Units and quantities
7. Sheets, zones and title blocks
8. Safety, earth and ground symbols
9. Wire and terminal identification (panel wiring)
10. Where to get the documents

---

## 1. Which standard covers what

| Standard | Covers | Use it for |
|---|---|---|
| IEC 60617 | Graphical symbols for diagrams (online database) | Symbol shapes, international style |
| IEEE 315 / ANSI Y32.2 | Graphic symbols for electrical and electronics diagrams | Symbol shapes, US style; also reference class letters |
| ASME Y14.44 (formerly IEEE 200) | Reference designations for electrical and electronics parts | Designator letters and numbering (R1, C5, U3) |
| IEC 81346-1 / -2 | Structuring principles and reference designations for industrial systems | Plant and panel documentation (`=PLANT+PANEL-K1`) |
| IEC 61082-1 | Preparation of documents used in electrotechnology | How diagrams are laid out: signal flow, connections, cross-references |
| IPC-2612 / IPC-2612-1 | Electronic diagramming documentation; symbol generation | Schematic content and symbol drawing rules for PCB work |
| IEC 60062 | Marking codes for resistors and capacitors | `4K7`, `2R2`, `100n`, tolerance letters |
| IEC 60063 | Preferred number series (E-series) | Standard resistor / capacitor values |
| IEC 60027 / ISO 80000 | Letter symbols, quantities and units | Writing units and quantities correctly |
| ISO 5457 / ASME Y14.1 | Drawing sheet sizes and layout | A4-A0 / ANSI A-E sheets, borders, zones |
| ISO 7200 | Title block data fields | What every title block must contain |
| ASME Y14.100 | Engineering drawing practices | "Unless otherwise specified" notes, revisions |
| IEC 60417 / ISO 7000 | Graphical symbols for use on equipment | Earth, protective earth, dangerous voltage |
| IEC 60445 | Identification of conductors and terminals | Wire colours and terminal marking in panels |
| NXP UM10204 | I2C-bus specification | Pull-up resistor calculation |
| USB Type-C specification | USB-C connector | CC resistor values |

## 2. Symbols: IEC 60617 or IEEE 315

| Part | IEC 60617 style | IEEE 315 style |
|---|---|---|
| Resistor | Rectangle | Zigzag |
| Variable resistor / potentiometer | Rectangle + arrow | Zigzag + arrow |
| Capacitor | Two parallel plates | Two plates (one curved for polarised in older drawings) |
| Inductor | Filled rectangle or loops (loops more common today) | Loops |
| Fuse | Rectangle with a line through it | S-curve or rectangle |
| Diode, LED, Zener, TVS | Triangle and bar (same in both) | Same |
| Transistors, MOSFETs | Same shapes in both (envelope circle optional) | Same |
| Logic gates | Rectangle with function sign (`&`, `≥1`) | Distinctive shapes (D-shape AND, curved OR) |
| Relay coil | Rectangle | Rectangle or circle |
| Ground / earth | See section 8 | See section 8 |

Rules:
- Choose **one** style for the whole project; write it in the notes ("Symbols per IEC 60617").
- Tool libraries usually let you switch resistor style (KiCad ships both `R` and `R_US`).
- ICs are rectangles with pins grouped by function (IPC-2612-1 and common practice): power top,
  ground bottom, inputs left, outputs right; pin names exactly as in the datasheet.

## 3. Reference designators

IEEE 315 / ASME Y14.44 style, as used on almost all board schematics:

| Letter(s) | Part | Notes |
|---|---|---|
| A | Assembly, sub-board, module | `A1` WiFi module (many also use `U` for modules) |
| BT | Battery, cell | |
| C | Capacitor | |
| D | Diode, LED, Zener, TVS, bridge | Older drawings use `CR` |
| DS | Display, lamp, indicator | Some use `DS` for LEDs used as indicators |
| F | Fuse, PTC fuse | |
| FB | Ferrite bead | Common practice (IEEE uses `E` / `FL`) |
| FL | Filter | |
| J | Connector, fixed (board side) | `P` for the plug on a cable; many boards use `J` for all |
| JP | Jumper, solder bridge | |
| K | Relay, contactor | |
| L | Inductor, choke | |
| LS / BZ | Loudspeaker, buzzer | |
| M | Motor | |
| MH / H | Mounting hole, hardware | Usually not in the parts list for assembly |
| P | Plug (cable side connector) | |
| PS | Power supply module | |
| Q | Transistor, MOSFET, IGBT, thyristor | |
| R | Resistor, potentiometer | |
| RT | Thermistor (NTC / PTC) | |
| RV | Varistor (MOV) | |
| S / SW | Switch, push button | |
| T | Transformer | |
| TP | Test point | |
| U | Integrated circuit, regulator, optocoupler | |
| X | Socket | |
| Y | Crystal, resonator, oscillator | |

Numbering rules:
- Number from top-left to bottom-right on each sheet, or by sheet hundreds (sheet 2 starts at
  R201) for large designs; choose one method and keep it.
- Never re-use a number for a different part after release; a removed part leaves a gap.
- Multi-unit parts keep one designator with unit letters (`U4A`, `U4B`).
- Industrial panels (cabinets, motor control) use **IEC 81346** designations instead
  (`-F1`, `-K3`, `-X1`); follow the edition and letter codes your customer specifies.

## 4. Component values: IEC 60062 codes

The letter replaces the decimal point, so a lost dot on a print or a photocopy cannot turn
4.7 kΩ into 47 kΩ.

| Written | Means | Written | Means |
|---|---|---|---|
| `R47` | 0.47 Ω | `47p` | 47 pF |
| `2R2` | 2.2 Ω | `4n7` | 4.7 nF |
| `100R` | 100 Ω | `100n` | 100 nF |
| `4K7` | 4.7 kΩ | `1u0` / `1µ0` | 1 µF |
| `100K` | 100 kΩ | `4u7` | 4.7 µF |
| `1M0` | 1 MΩ | `470u` | 470 µF |

Tolerance letters (IEC 60062): `F` = ±1 %, `G` = ±2 %, `J` = ±5 %, `K` = ±10 %, `M` = ±20 %.

On the schematic, add what matters for the part: `100n 50V X7R`, `10u 25V X5R 0805`,
`470u 35V 105°C`, `0R1 1% 1W`. Supply voltages use the same idea in net names: `+3V3`, `+1V8`.

## 5. Standard values: IEC 60063 E-series

| Series | Values per decade | Usual tolerance | Use |
|---|---|---|---|
| E6 | 6 | ±20 % | Electrolytic capacitors, inductors |
| E12 | 12 | ±10 % | Ceramic capacitors, general resistors |
| E24 | 24 | ±5 % (also 1 % parts) | General resistors |
| E48 | 48 | ±2 % | |
| E96 | 96 | ±1 % | Dividers, feedback, precision |
| E192 | 192 | ±0.5 % and better | Precision analog |

```
E6 : 1.0 1.5 2.2 3.3 4.7 6.8
E12: 1.0 1.2 1.5 1.8 2.2 2.7 3.3 3.9 4.7 5.6 6.8 8.2
E24: 1.0 1.1 1.2 1.3 1.5 1.6 1.8 2.0 2.2 2.4 2.7 3.0 3.3 3.6 3.9 4.3 4.7 5.1 5.6 6.2 6.8 7.5 8.2 9.1
```

Run `python scripts/e_series.py --nearest 4.6k --series E24` for the nearest value, and
`--divider` to pick a resistor pair for a ratio. Fewer different values on a board = cheaper
assembly and fewer mistakes: reuse values where the circuit allows.

## 6. Units and quantities

From IEC 60027 / ISO 80000 (SI):
- A space between number and unit: `4.7 kΩ`, `100 mA`, `24 V` (the IEC 60062 codes `4K7`,
  `100n` are the exception, written without space or unit).
- Prefix case matters: `k` (kilo), `M` (mega), `m` (milli), `µ` (micro; `u` is accepted when µ is
  not available), `n`, `p`. `mA` and `MA` differ by a factor of a billion.
- Units in upright letters; `V`, `A`, `W`, `Ω`, `F`, `H`, `Hz`, `°C`.
- State AC or DC and RMS or peak for voltages that can be either: `230 V AC RMS`, `325 V peak`.

## 7. Sheets, zones and title blocks

**Sheet size** (ISO 5457 / ASME Y14.1): A4 or A3 landscape for most boards (prints on an office
printer and reads on a laptop screen). Same size on every sheet.

**Zones:** a border with numbers along the top and bottom (1, 2, 3...) and letters along the
sides (A, B, C...). Cross-references then read "sheet 3, zone B4".

**Title block** (ISO 7200 data fields), bottom right of every sheet:

| Field | Example |
|---|---|
| Title | PUMP-MON controller - Power supply |
| Drawing / document number | PM-SCH-001 |
| Revision | 1.2 |
| Date of issue | 2026-12-04 |
| Sheet | 2 of 7 |
| Legal owner (company) | Your company name |
| Drawn by / approved by | Initials of the designer and the reviewer |
| Document type | Circuit diagram |

**Revision history** on sheet 1: revision, date, description of change, by, approved.

## 8. Safety, earth and ground symbols

| Meaning | Symbol reference | Use |
|---|---|---|
| Earth (ground), general | IEC 60417-5017 | Connection to earth |
| Protective earth (PE) | IEC 60417-5019 (earth symbol in a circle) | Safety earth of mains equipment, green-yellow wire |
| Frame or chassis | IEC 60417-5020 | Metal enclosure / chassis connection |
| Dangerous voltage | IEC 60417-5036 (lightning flash) | Mark mains and high-voltage areas |
| Signal ground (0 V of the circuit) | IEEE 315 / tool library ground symbol | The board's `GND` |

Use **different symbols and different net names** for different grounds (`GND`, `GND_ISO`,
`AGND`, `PE`, `CHASSIS`) and show on the drawing where (if anywhere) they are joined.

## 9. Wire and terminal identification (panel wiring)

For diagrams that include cabinet or field wiring (IEC 60445 and local wiring rules):
- Protective earth: green-yellow. Neutral: blue. Phase colours follow local rules (in India,
  check the current IS / CEA rules for the installation).
- Terminal blocks get designators (`X1`, `TB1`) and every terminal a number; the diagram shows
  terminal numbers at every field connection, so the wiring can be checked against the drawing.
- Cross-reference each wire to its other end ("to X2:5, sheet 4 zone C2").

## 10. Where to get the documents

- IEC 60617 and IEC 60417 symbol databases: std.iec.ch (subscription; symbols can be browsed
  online). Other IEC standards: webstore.iec.ch. In India, BIS adopts many IEC standards as IS/IEC.
- IEEE 315: IEEE standards store. ASME Y14.44 and Y14.100: asme.org.
- IPC-2612: shop.ipc.org.
- ISO 5457, ISO 7200: iso.org.
- I2C specification (UM10204): nxp.com (free). USB Type-C specification: usb.org (free).
- Tool manuals for symbol and ERC settings: docs.kicad.org and each tool's documentation.
