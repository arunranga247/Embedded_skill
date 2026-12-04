# Drawing rules: a schematic that reads like a document

These rules come from IEC 61082-1, IPC-2612 and long practice. Each has a reason; follow the
reason when a case is not covered.

Contents
1. Sheet plan and hierarchy
2. Layout on the sheet
3. Wires and junctions
4. Net labels and sheet connections
5. Net naming convention
6. Power and ground symbols
7. Symbols and pins
8. Parts: text, values and fields
9. Connectors
10. Notes, frames and markings
11. Safety areas and isolation barriers
12. Colour and printing
13. Example: one block drawn well

---

## 1. Sheet plan and hierarchy

```
Sheet 1  Cover: block diagram (or hierarchical sheet symbols), global notes, revision history
Sheet 2  Power input and supplies
Sheet 3  Microcontroller, clock, reset, programming header
Sheet 4  Field inputs
Sheet 5  Outputs (relays, drivers)
Sheet 6  Communication (RS-485, 4G, USB)
Sheet 7  Connectors and mechanical (mounting holes, fiducials, logos)
```

- One functional block per sheet; a big block can take two sheets, but never two blocks squeezed
  on one sheet.
- Hierarchical sheets (a sheet symbol with ports) for repeated circuits: draw the input circuit
  once and use it four times. Each copy gets its own designators.
- The order of sheets follows the signal or power flow, so the reader moves forward.

## 2. Layout on the sheet

- **Inputs on the left, outputs on the right**; signal flow left to right and top to bottom.
- **Higher voltages at the top, ground at the bottom.** Current flows "downhill" on the page.
- Group parts by function in clearly separated areas; leave white space between groups.
- Draw the circuit the way it works, not the way the IC pins are ordered: a feedback divider sits
  between output and FB, the decoupling capacitor next to the pin it decouples.
- Keep a straight main path; side parts (pull-ups, filters) branch off it.
- Place everything on the tool's connection grid (KiCad default 1.27 mm / 50 mil); off-grid pins
  and wires look connected but are not.

## 3. Wires and junctions

- Wires are horizontal and vertical lines. Diagonal lines only where convention uses them (a
  bridge rectifier drawn as a diamond).
- A **junction dot** at every place where three wires meet. Two wires crossing without a dot are
  **not** connected.
- **Avoid four-way junctions** (a cross with a dot). If the dot is lost in printing or copying, the
  connection is lost. Offset into two T-junctions instead:

```
  Avoid:              Use:
     |                   |
  ---•---             ---•
     |                   |
                         •---
                         |
```

- Wires end exactly on pin ends; never run a wire through a pin or along another wire.
- Short wires inside a block; between blocks or across the sheet, use net labels (section 4)
  instead of long wires that cross other circuits.

## 4. Net labels and sheet connections

- **Local label**: connects nets with the same name on the same sheet.
- **Hierarchical / sheet port**: connects a sheet to its sheet symbol; give it a direction
  (input, output, bidirectional, passive). Directions let ERC catch mistakes and tell the reader
  where a signal comes from.
- **Global label / power symbol**: same name connects everywhere. Use for supplies and a small
  number of system-wide signals only.
- Off-sheet labels show where the net goes when it is not obvious: `PUMP_RUN_IN  (to sheet 4, B3)`.
- Label every net that leaves its block, even when a wire would work: the name is documentation.
- One net, one name. Never connect two differently named labels to one wire (tools pick one name
  silently and the other disappears from the netlist).

## 5. Net naming convention

| Kind | Rule | Examples |
|---|---|---|
| Supplies | `+` value with the unit letter as the decimal point | `+24V_IN`, `+5V`, `+3V3`, `+1V8`, `VBAT` |
| Grounds | Separate names for separate grounds | `GND`, `AGND`, `GND_ISO`, `PE`, `CHASSIS` |
| Signals | UPPER_CASE, function first, then detail | `PUMP_RUN_IN`, `RELAY1_DRV`, `ADC_PRESS` |
| Active-low | `n` prefix | `nRESET`, `nCS_FLASH`, `nINT_IMU` |
| Differential pairs | `_P` / `_N` suffix (tools detect pairs) | `USB_D_P` / `USB_D_N`, `CAN_H` / `CAN_L` |
| Buses | Name with index range | `DATA[0..7]`, `ADDR[0..15]` |
| Bus signals | Bus name + protocol + pin | `I2C1_SCL`, `UART2_TX` (TX from the MCU's view) |

Write UART names from the microcontroller's point of view and cross them at the connector or the
other chip: `UART2_TX` (MCU pin) goes to the RX pin of the modem. Note the crossing on the drawing.

## 6. Power and ground symbols

- Positive supply symbols point **up**; ground symbols point **down**.
- Use different ground symbols for signal ground, chassis and protective earth (IEC 60417, see
  `standards.md` section 8), and different net names.
- If two grounds are joined at one point (`AGND` to `GND` under the ADC, `CHASSIS` to `GND`
  through 1 nF + 1 MΩ), draw that joint as a visible part (a net-tie or 0 Ω link) with a note.
- Every power net has exactly one source. Mark it for ERC (KiCad: a regulator output pin of type
  "power output", or a `PWR_FLAG` on a connector input).

## 7. Symbols and pins

- IC symbols: pins grouped by function, not package order: supplies top, grounds bottom, inputs
  left, outputs right, related pins together (all SPI pins, all ADC pins).
- Pin names exactly as in the datasheet, so anyone can compare with it. Pin numbers visible.
- **No hidden power pins.** Hidden pins connect silently to a net by name and cause invisible
  mistakes; show every power pin.
- Large ICs: split into units (power unit, GPIO port A, port B...). Draw the power unit with its
  decoupling capacitors.
- Unused pins: a no-connect mark on each, or the datasheet's required termination (pull-up,
  pull-down, tie to ground). Never leave a pin unmarked.
- Mark pin 1 and polarity on symbols of diodes, polarised capacitors and connectors.

## 8. Parts: text, values and fields

- Designator and value next to the part, horizontal, not crossing wires; text readable when the
  sheet is printed on A4 (1.27 mm / 50 mil text or larger).
- Value in one notation (IEC 60062 `4K7`, or SI `4.7 kΩ`) with the important rating:
  `100n 50V X7R`, `0R05 1% 1W`, `SMBJ33A`.
- General properties once in the notes ("Unless otherwise specified: resistors 1 % 0603 0.1 W;
  capacitors X7R 50 V 0603"); write only exceptions on parts.
- Fields on every part (not always visible): Footprint, Manufacturer, MPN, Supplier part number,
  Datasheet, DNP.
- DNP (do not place) parts: show "DNP" in the value or a cross on the symbol, and keep them in the
  BOM marked DNP.

## 9. Connectors

- Pin numbers and signal names on every connector, in pin order.
- Say what connects there, and the cable: `J3 FIELD INPUTS (to pump panel TB2, 4-core screened)`.
- Show the mating view if it can be confused (mirror images of headers and D-sub connectors are a
  classic mistake); note "viewed from the board side" or "viewed from the cable side".
- Group protection parts (TVS, series resistors, filters) right after the connector on the drawing,
  because that is where they must be on the board.

## 10. Notes, frames and markings

- Frame each functional area with a thin dashed rectangle and a title (`24 V INPUT PROTECTION`).
- Block notes next to the circuit: purpose, calculation, layout needs.
- Global notes on sheet 1, numbered so they can be referenced ("see note 4").
- Searchable tags in notes: `DANGER:`, `ASSUMPTION:`, `TODO:` (none left at release), `WHY:`.
- Test points shown as parts (`TP3 +3V3`), so they appear in layout and the bring-up plan.
- Jumpers and switches show the default position and its meaning (`JP2 fitted = 120R termination`).

## 11. Safety areas and isolation barriers

- Enclose mains or hazardous voltage areas in a dashed boundary with the dangerous-voltage symbol
  (IEC 60417-5036) and the voltage: `DANGER: 230 V AC`.
- Draw an isolation barrier as a dashed line running through the isolating parts (optocouplers,
  isolated DC-DC, transformer, digital isolator), with its rating: `Reinforced isolation, 4 kV,
  creepage 8 mm`. Nothing else may cross that line.
- Fuses, MOVs and earth connections for mains drawn on the mains side, close to the input.

## 12. Colour and printing

- The schematic must be fully readable in black and white: never let colour carry meaning alone.
- White or light background, black lines; thicker lines for buses only.
- Export to PDF as vector with searchable text, so a designator can be found with Ctrl+F.

## 13. Example: one block drawn well

```
 24 V INPUT PROTECTION                                                (dashed frame)
 --------------------------------------------------------------------------------------
  J1               F1               Q1
  1 o--------------[  ]----------[D      S]---+--------+--------+--------+---> +24V  (to sheet 3)
  +24V_IN                            G        |        |        |        |
                                     |        |        |        |        |
                                     +-->|----+        D2       C1       C2
                                     |   D1            |        |        |
                                     R2                |        |        |
                                     |                 |        |        |
  2 o--------------------------------+-----------------+--------+--------+---> GND
  GND

  F1  1A 32V fuse          Q1  P-MOSFET, Vds 40 V, Vgs max 20 V     R2  10K
  D1  15 V zener, cathode to Q1 source                             D2  SMBJ33A TVS
  C1  100n 50V X7R         C2  220u 50V 105°C

  WHY: Q1 gives reverse-polarity protection with almost no voltage drop: its drain is on the
       input side, so the body diode conducts first and R2 then turns Q1 fully on. D1 limits
       Vgs to 15 V (Q1 Vgs max 20 V). D2: 33 V standoff, clamps spikes above the 30 V maximum
       input. C1 decouples, C2 is the bulk capacitor for the supplies.
```
