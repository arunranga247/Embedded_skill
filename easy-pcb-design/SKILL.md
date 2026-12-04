---
name: easy-pcb-design
description: Design, review, fix or prepare for manufacturing a printed circuit board (PCB) the way experienced hardware engineers do, following published industry standards (IPC-2221, IPC-2152, IPC-7351, IPC-6012, IPC-A-600/610, IEC 62368-1 / 60664 for mains) and producing standard manufacturing files (Gerber X2, Excellon drill, BOM, pick-and-place, IPC-2581 / ODB++, fab notes, STEP). Uses trusted standard symbol / footprint / 3D libraries from the web and verifies them against datasheets. Explains everything simply with drawings and checklists so beginners and technicians can follow and maintain the design. Use this skill whenever the user mentions PCB, circuit board, schematic, layout, KiCad, EasyEDA, Altium, Eagle, Gerber, footprint, trace width, clearance, creepage, stackup, BOM, pick and place, JLCPCB / PCBWay / any fab or assembly order, board bring-up, or a hardware problem on a board they made, even if they do not say "PCB design".
---

# Easy PCB Design

A board is cheap to change on screen and expensive to change after it is made. This skill
helps produce boards that work the first time, can be made by any standard factory, and can be
understood and repaired later by someone who did not design them.

Goals, in order:

1. **Safe.** Mains voltage, batteries and motors can hurt people. Spacing, fusing and isolation
   follow the standards, never a guess.
2. **Works first time.** Requirements, block diagram, checked parts, checked footprints, review
   before ordering.
3. **Any factory can make it.** Design rules inside normal factory capability; standard output
   files with clear fabrication notes.
4. **Easy to understand and maintain.** Block diagram, labelled schematic sheets, notes on the
   board, a parts list with real part numbers, a revision history, everything in git.
5. **Easy to bring up and fix.** Test points, status LEDs, a programming header, and a bring-up
   plan written before the board arrives.

Write all documents, schematic notes and commit messages as the user's own engineering work:
no assistant, AI or tool names in the deliverables.

## Which reference to read

| Task | Read |
|---|---|
| Spacing, trace width, current, via size, board class, which standard says what | `references/standards.md` |
| Power, MCU, field I/O, RS-485, 4-20 mA, relays, RF / 4G, EMC, thermal, DFM / DFA / DFT | `references/design-rules.md` |
| Symbols, footprints and 3D models from the web, verifying them, naming | `references/libraries.md` |
| Gerber / drill / BOM / pick-and-place / fab notes, KiCad command-line export, git layout | `references/outputs.md` |
| Review checklists, first power-up, finding and fixing board problems | `references/review-and-bringup.md` |

Scripts (run with Python 3, no extra packages):

- `scripts/trace_width.py` - trace width for a current (IPC-2221 formula), with a note to confirm with an IPC-2152 calculator.
- `scripts/check_fab_outputs.py` - checks a folder or zip of manufacturing files: all copper / mask / silk / outline / drill layers present, Gerber X2 attributes, BOM and placement columns.

---

## Workflow

Follow these steps for a new board. For a change to an existing board, do steps 1, then only
the affected steps, then 8-10.

### Step 1: Requirements in plain words

Write `docs/requirements.md` (half a page is enough):

- What the board does, in 3-6 sentences.
- Power input: voltage range, source (adapter, 24 V panel supply, battery, mains), worst case.
- Every connector: what connects, voltage, current, cable length, indoor/outdoor.
- Environment: temperature, humidity, dust, vibration, enclosure, mounting.
- Safety and certification needs (mains? touchable metal? CE / BIS / UL?).
- Size limits, quantity, budget per board, assembly by hand or by factory.

If something is unknown, write a clearly labelled `ASSUMPTION:` and tell the user.

### Step 2: Block diagram first

Draw the board as blocks before any schematic. It is the page technicians look at first.

```
  24 V IN ---[fuse]--[reverse protect]--[TVS]--+--> [Buck 24->5 V] --> [LDO 5->3.3 V] --> MCU, sensors
  (2-pin, keyed)                               |
                                               +--> Relay coils (24 V) <-- [ULN2803] <-- MCU
  Field inputs x4 --[opto-isolators]--> MCU GPIO
  4-20 mA x2 -----[150R shunt + filter + clamp]--> MCU ADC
  RS-485 ---------[TVS]--[isolated transceiver]--> MCU UART
  4G modem <------[4 V / 2 A supply, 1000 uF]---- MCU UART      Antenna: u.FL, keep-out zone
  SWD header, reset button, status LEDs (power, run, error)
```

Write voltage and current on every power arrow; it decides trace widths, regulator choice and
heat.

### Step 3: Choose parts

- Prefer parts that are **in stock at more than one distributor** and **active** (not NRND or
  obsolete). For factory assembly, prefer the assembler's basic / preferred parts list.
- Every part gets a **manufacturer part number (MPN)** at selection time, not later.
- Check ratings with margin: voltage at least 1.5x the worst case (2x for capacitors on
  supply rails, because ceramic capacitors lose capacitance under DC bias), current, power,
  temperature range.
- Keep the number of different values small (one 10k, one 100nF, ...): cheaper and fewer mistakes.

### Step 4: Schematic that reads like a document

- Split into sheets by block: `power`, `mcu`, `inputs`, `outputs`, `comms`, `connectors`.
- Signals flow left to right, power at the top, ground at the bottom.
- **Name every net** that leaves a small area (`RS485_A`, `PUMP_RUN_IN`, `+3V3`, `VIN_24V`).
- Next to each part group, a short note: what it does and why the value (`R5: 150R, 20 mA -> 3.0 V
  max at ADC`). Put design calculations in notes, not only in someone's head.
- Mark test points, DNP (do not place) parts, and anything safety-related (`DANGER: 230 V`).
- Run ERC (electrical rules check) and fix or explain every warning.

### Step 5: Footprints from standard libraries (and verify them)

Use the tool's official libraries or the manufacturer's own CAD files first; then trusted
library sites. **Verify every footprint against the datasheet's recommended land pattern** before
layout. Details and the verification checklist: `references/libraries.md`.

### Step 6: Board setup: factory rules and stackup

Before placing anything, set design rules from the chosen factory's capability page, with margin.
If no factory is chosen, use these safe defaults that almost every factory accepts:

| Rule | Safe default |
|---|---|
| Layers / thickness / copper | 2 or 4 layers, 1.6 mm FR-4, 1 oz (35 um) outer |
| Track / space (signals) | 0.15 mm / 0.15 mm (6 mil / 6 mil) |
| Via | 0.3 mm drill / 0.6 mm pad |
| Copper to board edge | 0.5 mm |
| Minimum annular ring | 0.15 mm |
| Silkscreen text | 1.0 mm height, 0.15 mm line |
| Finish / mask | Lead-free HASL or ENIG (ENIG for fine-pitch parts), green mask |

Voltage spacing and current widths come from `references/standards.md`, not from the
defaults above. Use 4 layers when there is a 4G modem, fast digital, or a tight board: a solid
ground plane solves many noise problems for little cost.

### Step 7: Placement, then routing

Placement decides 80% of the result. Order:

1. Mechanical first: board outline, mounting holes, connectors, buttons, LEDs, enclosure limits.
2. Group by block exactly as in the block diagram; keep high-voltage, power, analog, digital and
   RF areas apart, with the separation shown on the silkscreen.
3. Decoupling capacitors next to their pins; crystal next to the MCU; regulators near the load
   they feed; protection parts right at the connector.
4. Route power and critical signals first, then the rest. Keep a solid ground plane; do not cut
   it under signals.

Rules for each type of circuit: `references/design-rules.md`.

### Step 8: Checks

Run DRC (design rules check) with the factory rules, then the review checklists in
`references/review-and-bringup.md` (schematic review, layout review). Fix or explain every item.
A second person reviewing the board is the cheapest bug-finder there is.

### Step 9: Manufacturing files

Produce the standard file set and check it with `scripts/check_fab_outputs.py`. Look at the
Gerbers in a separate Gerber viewer (the factory sees the Gerbers, not the design file). File
list, formats, fab notes template and KiCad command-line export: `references/outputs.md`.

### Step 10: Version, git and handover

- Board revision on the silkscreen (`PUMP-MON v1.2  2026-12`), in the files and as a git tag.
- `CHANGELOG.md` lists each revision's changes and why (with the problem found on the previous one).
- Hardware repository layout and `.gitignore`: `references/outputs.md`.
- Commit / tag / push only when the user asks; preparing the files is always fine.

### Step 11: Bring-up plan

Before the boards arrive, write `docs/bringup.md`: what to measure first, expected values,
what to do if wrong. Template in `references/review-and-bringup.md`.

---

## Finding and solving board problems

When a board does not work, do not start by changing the design. Follow the method in
`references/review-and-bringup.md`: describe the symptom, power from a current-limited supply,
measure rails, check by blocks, compare with the schematic and the Gerbers (not just the design
file), prove the cause, then fix with the smallest change (bodge wire / part change) and record
it as an ECO (engineering change) for the next revision.

Report as: Problem, Cause (with measurements), Fix on this board, Change for next revision,
How it was checked.

## Explaining to a non-expert

- Start with the block diagram and one photo or 3D view with the blocks marked.
- Explain what each connector is for and what must never be connected there.
- Use real comparisons (a ground plane is like a wide, quiet road for return current; a TVS diode
  is a pressure-relief valve for voltage spikes).
- End with what they can safely check with a multimeter and what needs an engineer.

## Final checklist

- [ ] Requirements and block diagram written; voltages and currents on power paths.
- [ ] Every part has an MPN, is active and in stock; ratings have margin.
- [ ] Schematic split into blocks, nets named, notes explain values; ERC clean or explained.
- [ ] Every footprint verified against the datasheet (pin 1, pin map, pads, courtyard, 3D).
- [ ] Factory rules set; voltage spacing and current widths from the standards.
- [ ] Protection at every external connector; decoupling at every IC; solid ground plane.
- [ ] Test points, programming header, status LEDs, polarity and pin-1 marks, revision on silkscreen.
- [ ] DRC clean; schematic and layout review checklists done.
- [ ] Gerber X2 + drill + BOM + placement + fab notes + PDFs + STEP generated and checked with the script and a Gerber viewer.
- [ ] Git: sources committed, outputs released per revision, CHANGELOG updated, no AI names.
- [ ] Bring-up plan written.
