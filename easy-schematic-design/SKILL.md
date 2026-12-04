---
name: easy-schematic-design
description: Design, draw, review or fix electronic schematics (circuit diagrams) the way experienced hardware engineers do, following published standards - IEC 60617 / IEEE 315 graphical symbols, IEEE 315 / ASME Y14.44 reference designators, IEC 60062 value codes (4K7, 100n), IEC 60063 E-series standard values, IEC 61082-1 and IPC-2612 diagram rules, ISO 5457 / ISO 7200 sheets and title blocks, IEC 60417 safety and earth symbols - with worked calculations for every value, worst-case and derating checks, ERC, and review checklists. Produces schematics that read like a document, so beginners and technicians can understand, maintain and repair the design. Use this skill whenever the user mentions a schematic, circuit diagram, circuit design, choosing resistor / capacitor values, voltage divider, pull-up, LED resistor, op-amp, transistor or MOSFET switch, relay driver, sensor interface, power supply circuit, reference designators, net names, title block, ERC, schematic review, KiCad Eeschema, EasyEDA, Altium, OrCAD or Eagle schematic, even if they do not say "schematic".
---

# Easy Schematic Design

The schematic is the master document of a board. The layout, the parts list, the firmware pin
map and every future repair come from it. A schematic that is correct but hard to read still
causes mistakes, so this skill aims for both: **right values, proved by calculation**, and
**a drawing anyone can follow**.

Goals, in order:

1. **Safe.** Mains, batteries, motors and long field cables are handled with protection,
   isolation and clear warnings on the drawing.
2. **Correct.** Every value has a calculation, checked at worst case (supply, tolerance,
   temperature), and every part is used inside its derated ratings.
3. **Standard.** Symbols, reference designators, value notation, sheets and title blocks follow
   published standards, so any engineer or factory reads it the same way.
4. **Readable.** Signals flow left to right, one function per area, named nets, notes that
   explain why. A technician can find any part and any signal quickly.
5. **Ready for the next step.** Every part has a footprint and manufacturer part number; ERC is
   clean; layout notes are written; the design is in git.

Write all drawings, notes, documents and commit messages as the user's own engineering work:
no assistant, AI or tool names anywhere in the deliverables.

## Which reference to read

| Task | Read |
|---|---|
| Which standard says what: symbols, designators, value codes, E-series, units, sheets, title block, safety symbols | `references/standards.md` |
| How to draw: sheet layout, wires, junctions, labels, net names, power and ground symbols, notes, hierarchy | `references/drawing-rules.md` |
| Calculating values: LED, divider, pull-ups, I2C, RC filter, transistor / MOSFET, relay, opto, 4-20 mA, crystal, regulator, fuse, TVS, RS-485, USB-C | `references/circuit-blocks.md` |
| ERC, worst-case and derating, review checklist, common mistakes, outputs, handover to layout, git | `references/review-and-erc.md` |

Scripts (Python 3, no extra packages):

- `scripts/e_series.py` - nearest standard value (E6 to E192), IEC 60062 code (4K7, 100n),
  voltage divider / regulator feedback pair from standard values, LED resistor.
- `scripts/check_schematic.py` - checks KiCad schematic files: unannotated or duplicate
  designators, non-standard prefixes, missing value / footprint / MPN, non-standard values,
  missing title block fields.

---

## Workflow

For a new design follow every step. For a change to an existing schematic, do step 1 for the
change, the affected steps, then 8-10.

### Step 1: Requirements and interfaces

Write `docs/requirements.md` with:

- What the circuit does, in 3-6 sentences.
- Power: source, voltage range (minimum, normal, maximum, and spikes), current available.
- **Interface table**, one row per connector pin or signal that leaves the board:

| Connector | Pin | Signal | Direction | Voltage / current | Cable / distance | Protection needed |
|---|---|---|---|---|---|---|
| J1 | 1 | +24V_IN | in | 18-30 V, 1 A | 2 m | fuse, reverse, TVS |
| J3 | 2 | PUMP_RUN_IN | in | 24 V dry contact | 50 m | opto, RC filter |

- Environment (temperature range, humidity), safety needs, standards the product must meet.
- **Power budget** table: each rail, each load, typical and peak current, total with margin.

Unknown values are written as `ASSUMPTION:` and listed for the user.

### Step 2: Block diagram and sheet plan

Draw blocks with the voltage and current on every power arrow, then plan one schematic sheet
per block (power, MCU, inputs, outputs, communication, connectors). The first sheet holds the
block diagram (or hierarchical sheet symbols), the notes and the revision history.

Use A4 or A3 landscape sheets (ISO 5457) with a zone grid and a title block with the ISO 7200
fields (title, drawing number, revision, date, sheet x of y, owner, drawn / approved by).

### Step 3: Choose the standards and keep to them

- **Symbols:** IEC 60617 (rectangular resistor; usual in India, Europe, most of the world) **or**
  IEEE 315 (zigzag resistor; usual in the USA). Choose one, use it on every sheet, and state it
  in the notes. Never mix styles in one drawing.
- **Reference designators:** IEEE 315 / ASME Y14.44 style (R, C, L, D, Q, U, J, K, F, Y, TP...)
  for board schematics. Table in `references/standards.md`.
- **Values:** IEC 60062 code (`4K7`, `2R2`, `100n`, `4u7`) or SI with a space (`4.7 kΩ`), one
  style throughout. Values from the IEC 60063 E-series (`scripts/e_series.py`).

### Step 4: Design each block with calculations

For every block, calculate before drawing: formulas, worst-case and worked examples are in
`references/circuit-blocks.md`. Follow the datasheet's application circuit for ICs and
regulators; it is the manufacturer's tested design.

Write each calculation next to the circuit as a short note:

```
R12/R13 divider: 24 V max 30 V -> ADC. Vout = Vin x 14K3 / (100K + 14K3) = 3.00 V at 24 V,
3.75 V at 30 V -> clamped by D5 to 3V3. 1 %, worst-case error 2 %.
```

### Step 5: Draw it so it reads like a document

The drawing rules (`references/drawing-rules.md`), short version:

- Signals flow **left to right**, positive supplies at the **top**, ground at the **bottom**.
- One function per area, framed and titled (`24 V INPUT PROTECTION`).
- **Name every net** that leaves its area; use the naming convention (`+3V3`, `GND`,
  `RS485_A`, `nRESET`, `USB_D_P`).
- Junction dot at every connection; no four-way junctions; wires end on pins, on grid.
- Decoupling capacitors drawn next to the IC pins they serve.
- Connectors show pin numbers, signal names and what plugs in there.
- Mains and isolation areas enclosed, labelled with the IEC 60417 dangerous-voltage symbol and
  the voltage; the isolation barrier drawn with its rating.

### Step 6: Complete the part data

Every placed part carries: reference, value (with rating where it matters: `100n 50V X7R`),
footprint, manufacturer, MPN, datasheet link, and DNP if not fitted. Write general values once
in an **"Unless otherwise specified"** note (`Resistors: 1 %, 0603, 0.1 W`), and only exceptions
on the parts.

### Step 7: Notes that explain why

- Global notes on sheet 1: symbol standard, units, "unless otherwise specified" values,
  meaning of markings (DNP, test points), safety notes.
- Block notes next to each circuit: purpose, calculation, part choice reason, layout needs
  (`Place C21 within 2 mm of U3 pin 7`, `RS485_A/B: route as pair`).
- Use the same searchable tags as the firmware: `DANGER:`, `ASSUMPTION:`, `TODO:`, `WHY:`.

### Step 8: Check

1. Annotate (number) all designators, then run **ERC** (electrical rules check). Fix every error;
   for each remaining warning add a no-connect flag or a note saying why it is fine.
2. Run `python scripts/check_schematic.py <project folder>` on KiCad projects.
3. Worst-case and derating check for every power part and every calculated value
   (`references/review-and-erc.md`).

### Step 9: Review

Go through the review checklist in `references/review-and-erc.md`, ideally with a second
person. Compare every IC's connections with its datasheet pin table, pin by pin.

### Step 10: Outputs, version and handover

- PDF (vector, searchable text, one page per sheet), netlist, BOM, design notes.
- Revision in the title block and the revision history; `CHANGELOG.md` entry; git tag at release.
- Layout notes for the board designer: critical placement, net classes (power widths, pairs,
  impedance, high-voltage spacing), keep-outs. (The `easy-pcb-design` skill continues from here.)
- Commit / tag / push only when the user asks; preparing files is always fine.

---

## Finding and solving schematic problems

When a built board misbehaves and the schematic is suspected:

1. Write the exact symptom and the measurements.
2. Find the signal's path on the schematic from source to load; mark every part on the way.
3. Compare each part with its datasheet: pin numbers, pin functions, absolute maximum ratings,
   required external parts (pull-ups, enable pins, compensation, load capacitors).
4. Recalculate the values at worst case; check the parts actually fitted (BOM vs board).
5. Prove the cause on the board (change one thing), then fix the schematic, add an ECO note and
   a revision entry.

Report as: **Problem, Cause (with evidence), Fix on built boards, Schematic change, Checked.**
The common mistakes table in `references/review-and-erc.md` lists frequent causes.

## Explaining a schematic to a non-expert

- Start from the block diagram; show where each block sits on which sheet.
- Follow one signal end to end with a highlighter ("the pump contact enters at J3, passes the
  opto-isolator U5, and reaches the controller at pin PA3").
- Explain symbols with real comparisons (a capacitor is a small water tank that smooths the
  supply; a TVS diode is a pressure-relief valve for voltage spikes).
- Say what can be measured safely with a multimeter and where (test points), and what must not
  be touched (`DANGER` areas).

## Final checklist

- [ ] Requirements, interface table and power budget written; assumptions listed.
- [ ] Block diagram on sheet 1; one sheet per block; ISO 7200-style title block on every sheet.
- [ ] One symbol standard (IEC 60617 or IEEE 315), stated in the notes.
- [ ] Designators IEEE 315 / ASME Y14.44 style, all annotated, no duplicates.
- [ ] Values in one notation (IEC 60062 or SI), from E-series, with ratings where they matter.
- [ ] Every calculated value has a note; worst-case and derating checked.
- [ ] Signals left to right, supplies up, ground down; nets named; junction dots, no 4-way junctions.
- [ ] Protection on every external connection; decoupling at every IC; safe defaults at power-up.
- [ ] Mains / isolation areas marked with the IEC 60417 symbol, voltage and isolation rating.
- [ ] Every part: footprint, manufacturer, MPN, datasheet; DNP marked.
- [ ] ERC clean or explained; `check_schematic.py` clean; review checklist done.
- [ ] PDF, netlist, BOM, layout notes produced; revision updated; no AI names in any file.
