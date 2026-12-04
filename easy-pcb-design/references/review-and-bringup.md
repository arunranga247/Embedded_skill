# Reviews, first power-up and fixing board problems

Most board mistakes can be found on screen in an hour of careful review. The ones that get
through are found quickly with a calm, step-by-step bring-up. This file has the review
checklists, a bring-up plan template, a method for finding board problems, a table of common
problems, and how to record fixes.

Contents
1. Schematic review checklist
2. Layout review checklist
3. Before-ordering checklist
4. Bring-up plan template
5. Finding a board problem: the method
6. Common board problems and their causes
7. Recording fixes (bodges and ECOs)

---

## 1. Schematic review checklist

Power
- [ ] Every IC power pin connected, with its own 100 nF decoupling capacitor nearby on the schematic.
- [ ] Every regulator: input voltage rating above the worst case (including the TVS clamp
      voltage), output current with margin, heat calculated, enable pin connected.
- [ ] Input protection present: fuse/PTC, reverse polarity, TVS, bulk capacitor.
- [ ] Power-good LED on main rails.

Microcontroller
- [ ] Boot / strapping pins at the correct level; reset circuit; crystal load capacitors calculated.
- [ ] Programming / debug header pins match the programmer's pinout.
- [ ] Pin assignments checked against the MCU's pin function table (the peripheral really is
      available on that pin; ADC pins really are ADC; 5 V-tolerant only where 5 V can appear).
- [ ] UART TX of one side goes to RX of the other.
- [ ] I2C pull-ups present (once per bus); no address conflicts.

Inputs and outputs
- [ ] Every input from outside the box: protection, filtering, defined level when disconnected.
- [ ] Every coil: driver + flyback diode; outputs OFF while the MCU starts.
- [ ] 4-20 mA shunt value gives full scale inside the ADC range.
- [ ] RS-485 / CAN: termination selectable, TVS, A/B labelled.

General
- [ ] Every part has an MPN; ratings checked (voltage, current, power, temperature).
- [ ] Net names on every signal that leaves a sheet; no unnamed nets crossing sheets.
- [ ] ERC clean, or each remaining warning explained in a note.
- [ ] Notes explain non-obvious values and calculations.
- [ ] Connector pinouts match the cable / other board (check from both sides: male vs female, mirror).

## 2. Layout review checklist

Mechanical
- [ ] Board outline, mounting holes and connector positions match the enclosure drawing.
- [ ] STEP export checked in the enclosure (heights, openings, lid).
- [ ] Connectors at the edge, facing outward; cable entry has room.

Power and ground
- [ ] Solid ground plane, no slots under signal traces; ground stitching vias.
- [ ] Power trace widths and via counts match the current (standards.md section 4-5).
- [ ] Buck regulator hot loop small, layout follows the datasheet.
- [ ] Decoupling capacitors next to their pins with short via to ground.
- [ ] Exposed pads have thermal vias; hot parts have copper area.

Signals
- [ ] Crystal next to MCU, nothing routed under it.
- [ ] Differential pairs (USB, RS-485, CAN) routed together; USB 90 ohm, matched length.
- [ ] RF feed 50 ohm per the factory's stackup; antenna keep-out empty on all layers.
- [ ] Analog away from switching nodes and relay drivers.

Safety and spacing
- [ ] High-voltage spacing and slots per standards.md section 2-3; HV area marked on silkscreen.
- [ ] Isolation gap not crossed by any copper, plane or part (except the isolating part).

Manufacturing and service
- [ ] DRC clean with the factory's rules; no unconnected items.
- [ ] Fiducials, polarity marks, pin-1 marks visible after assembly.
- [ ] Test points on rails, ground, reset, UART, key signals; labelled.
- [ ] Board name, revision and date on silkscreen; connector functions labelled.
- [ ] Silkscreen not on pads; text readable (1 mm+), not under parts.

## 3. Before-ordering checklist

- [ ] Schematic and layout reviews done; issues fixed or accepted in writing.
- [ ] Footprints of all connectors, modules, power parts and new parts verified (libraries.md section 2);
      1:1 paper print test done for connectors.
- [ ] Gerbers checked in a Gerber viewer, layer by layer; `check_fab_outputs.py` passes.
- [ ] Fab notes match the order form (layers, thickness, finish, copper, impedance, class).
- [ ] BOM parts in stock at the assembler; alternates noted.
- [ ] Assembly preview: rotation and polarity of every part checked.
- [ ] Revision number new and on the silkscreen; sources committed and tagged.

## 4. Bring-up plan template

Save as `docs/bringup.md` before the boards arrive. Fill in expected values from the design.

```
# Bring-up: <BOARD> v<REV>

Equipment: bench supply with current limit, multimeter, oscilloscope (if available),
           programmer (<model>), USB-UART adapter (3.3 V), magnifier / microscope, thermal camera or finger test.

## 0. Look before power
- Visual check with magnification: solder bridges on fine-pitch parts, missing parts,
  part orientation (diodes, ICs, electrolytics), tombstoned chips.
- Resistance from each rail to GND (power off):
    VIN_24V - GND  expected > 1 kohm    measured: ____
    +5V     - GND  expected > 100 ohm   measured: ____
    +3V3    - GND  expected > 100 ohm   measured: ____
  A few ohms = short. Do not power up; find it first.

## 1. First power
- Supply: 24 V, current limit 100 mA. Expected no-load current: ~__ mA.
- If current hits the limit: switch off, find the short (thermal camera / touch which part warms).
- Measure each rail at its test point:
    +5V  expected 4.9-5.1 V   measured: ____
    +3V3 expected 3.25-3.35 V measured: ____
- Check no part is hot after 1 minute.

## 2. Microcontroller
- Connect programmer; read device ID. Flash a "blink + UART hello" test program.
- Crystal running (scope on crystal output or clock-out pin, or firmware reports clock source).

## 3. Each block, one at a time
| Block | Test | Expected | Result |
|---|---|---|---|
| Inputs | Short field input 1 to common | LED on, firmware reads 1 | |
| Relays | Firmware switches relay 1 | Click, LED on, contact closes | |
| 4-20 mA | Inject 4 / 12 / 20 mA | ADC reads ~0.6 / 1.8 / 3.0 V | |
| RS-485 | Loop to a USB-RS485 adapter | Messages both ways | |
| 4G | Power modem, send AT | "OK", registers on network | |

## 4. Full-load and soak
- All relays on, modem transmitting: supply current ____ (expected ____), rails stay in range,
  temperatures acceptable after 30 minutes.

## Problems found
(one line each: symptom, cause, fix, change for next revision - see section 7)
```

Bring up **one board first**. Do not power all boards at once with an unknown fault.

## 5. Finding a board problem: the method

1. **Write down the symptom exactly.** "No 3.3 V, 24 V input draws 450 mA" is a symptom; "the board
   is dead" is not.
2. **Make it safe and repeatable.** Current-limited supply, the same firmware, the same setup. Note
   whether it happens on one board or all boards (one board = assembly fault; all boards = design fault).
3. **Look.** Magnifier on the suspect area: bridges, wrong part, rotated part, cracked part, missing
   solder on exposed pads.
4. **Measure from the power input outward.** Rails first, then clocks and reset, then the block that
   fails. Compare each reading with the value expected from the schematic.
5. **Compare with the files the factory used.** Open the Gerbers and the BOM / placement file of that
   order, not only the current design file - the error may be in the outputs (wrong rotation, missing
   paste layer, swapped files).
6. **Prove the cause.** Change one thing that the cause predicts should fix it (lift a pin, add a wire,
   change a resistor) and see the symptom go away. If it does not, the cause was wrong - go back.
7. **Fix with the smallest change** on the existing boards, record it (section 7), and fix the design
   for the next revision.

Report each problem as:

```
Problem:   <exact symptom>
Cause:     <what was wrong, with measurements that prove it>
Fix now:   <bodge on existing boards, with photo>
Next rev:  <design change>
Checked:   <how the fix was tested, on how many boards>
```

## 6. Common board problems and their causes

| Symptom | Common causes | Check |
|---|---|---|
| Supply goes to current limit at power-up | Solder bridge, reversed tantalum / diode / IC, wrong-value part, short in footprint | Rail-to-GND resistance; thermal camera or touch to find the warm part |
| A rail is missing or low | Regulator enable pin floating/wrong, wrong feedback resistors, rotated regulator, missing input capacitor | Measure enable, input, feedback voltage against datasheet |
| Regulator hot | Load too high, LDO dropping too much voltage, oscillation (wrong output capacitor ESR / value) | Current on that rail; scope the output for ripple/oscillation |
| MCU cannot be programmed | Wrong debug pinout, NRST held low, BOOT pin wrong, no supply on VDDA/VDDIO, crystal-related lockup | Measure every MCU supply pin and NRST; check header pin 1 orientation |
| MCU runs from internal clock but not crystal | Wrong load capacitors, crystal footprint rotated, long traces, wrong crystal type | Firmware clock source; load cap calculation |
| UART silent | TX/RX swapped, wrong voltage level, baud rate / clock wrong | Scope on TX; swap with wires to test |
| I2C device not found | Missing pull-ups, wrong address pin level, SDA/SCL swapped | Scan bus; measure idle level (should be high) |
| RS-485 errors on long cable | Missing / extra termination, A/B swapped, no bias, ground difference | Termination resistance between A-B with power off (~60 ohm for two terminators) |
| USB not detected | D+/D- swapped, missing CC resistors (USB-C), ESD part wrong footprint, crystal accuracy | Check CC 5.1 k to GND; inspect D+/D- |
| 4G modem resets / no network | Supply sags during transmit, antenna keep-out violated, wrong antenna match | Scope supply during transmit (dips below the module minimum = power problem) |
| Relays switch at power-up | Driver input floating while MCU resets | Pull-down on driver inputs |
| Random resets near relays / motors | Missing flyback diode or snubber, ground bounce, EMI into reset line | Scope reset and supply when the relay switches |
| Noisy ADC readings | Missing filter, switching noise, no reference decoupling, ground return through analog | Short the input to GND and look at noise; average in firmware only after fixing hardware |
| Part does not fit | Wrong footprint variant, imperial/metric mix-up, mirrored connector (viewed from wrong side) | Compare footprint with datasheet drawing |
| Tombstoned (standing) chip parts | Unequal pad sizes / thermal connection, pad too big | Thermal relief on pads connected to pours |
| Parts placed rotated by the assembler | CPL rotation offset, pin-1 convention differs | Assembly preview; fix rotations in CPL |

## 7. Recording fixes (bodges and ECOs)

Every change made on built boards gets an entry in `docs/eco.md` (engineering change order) and in
the next revision's `CHANGELOG.md`:

```
ECO-003   Board: PUMP-MON v1.1   Date: 2026-12-04
Problem:  UART1 TX/RX swapped at J4 (pins 2 and 3).
Fix now:  Cut traces near J4 pins 2 and 3, two bodge wires (30 AWG). Photo: docs/img/eco-003.jpg
Applies:  All v1.1 boards (serial numbers 001-020). Done on: 001-020.
Next rev: Swap nets at J4 in schematic (fixed in v1.2).
Checked:  Loopback test and Modbus test passed on 3 boards.
```

Mark bodged boards (sticker or marker: `ECO-003`) so anyone repairing them later knows the board
differs from the drawings.
