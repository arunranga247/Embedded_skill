# ERC, worst case, derating, review and handover

Contents
1. ERC: electrical rules check
2. Derating: using parts below their limits
3. Worst-case analysis
4. Schematic review checklist
5. Common schematic mistakes
6. Outputs
7. Handover notes for layout
8. Revisions, ECOs and git

---

## 1. ERC: electrical rules check

ERC compares how pins are connected with their **pin types**. It is only as good as the pin
types in the symbols, so check those in new symbols.

| Pin type | Meaning |
|---|---|
| Input | Needs a driver on the net |
| Output | Drives the net (two outputs on one net = conflict) |
| Bidirectional | Either |
| Tri-state | Output that can switch off (buses) |
| Passive | Resistors, capacitors, connectors: no rules |
| Power input | Needs a power source on the net |
| Power output | A power source (regulator output) |
| Open collector / open drain | Can share a net with others; needs a pull-up |
| Not connected | Must stay unconnected |

Common messages and the right fix:

| ERC message | Usual cause | Fix |
|---|---|---|
| Power input pin not driven | Supply enters through a connector (passive pin) | Add a power flag on that net (KiCad `PWR_FLAG`), once |
| Pin not connected | Unused IC pin | No-connect mark if the datasheet allows; otherwise connect as required |
| Output connected to output | Two drivers on one net, or wrong pin type in a symbol | Fix the circuit, or correct the symbol pin type |
| Input pin not driven | Missing connection or pull-up | Connect it; add the pull resistor |
| Label not connected / single-pin net | Typo in a label, wire not touching a pin | Fix the label name; reconnect the wire |
| Different net names on one net | Two labels on one wire | Keep one name |
| Unannotated / duplicate designator | Annotation not run, copied part | Annotate the whole project |

Rules: fix every error. A warning stays only with a no-connect mark or a note saying why it is fine.
Never switch an ERC rule off to make a report clean.

## 2. Derating: using parts below their limits

Parts used at their full rating fail early, especially when hot. Typical derating used in
industrial design (in the spirit of IPC-9592 and NASA EEE-INST-002; use your company's or
customer's derating rules where they exist):

| Part | Use at most | Note |
|---|---|---|
| Resistor power | 50-60 % of rated power | Rating falls above ~70 °C |
| Resistor voltage | 75 % of the maximum working voltage | High-value resistors in mains dividers: use several in series |
| Ceramic capacitor voltage | 50-80 %; choose 2x the voltage for bulk | Capacitance falls with DC bias |
| Aluminium electrolytic | 80 % voltage; ripple current within rating | Life roughly doubles for every 10 °C cooler |
| Tantalum (MnO2) | 50 % voltage | Fails short; avoid on low-impedance supplies |
| Polymer capacitors | 80-90 % voltage | |
| Diodes, transistors, MOSFETs | 75 % voltage, 50-75 % current | Junction temperature well below maximum (e.g. ≤ 110-125 °C) |
| ICs (supply voltage) | Inside the recommended operating range, never at absolute maximum | Absolute maximum is a damage limit, not an operating point |
| Connectors | 50-70 % of rated current per pin | Several pins in parallel for power |
| Fuses | Normal current ≤ 75 % of rating | See the maker's temperature curve |
| Regulators | ≤ 70 % of rated current at peak load | Check heat |

## 3. Worst-case analysis

For each calculated circuit, write a short table:

| Quantity | Min | Nominal | Max | Limit | OK? |
|---|---|---|---|---|---|
| ADC input at 30 V supply (R12/R13 1 %) | 3.69 V | 3.75 V | 3.82 V | Clamp at 3.6 V | Clamp needed: D5 added |
| Opto LED current at 18-30 V (4K7 1 %) | 3.5 mA | 4.9 mA | 6.2 mA | 50 mA max, CTR min at 3.5 mA OK | Yes |
| LDO junction temp at 60 °C ambient | | | 98 °C | 125 °C | Yes |

Simple method: move each input to the end that makes the result worse (supply, tolerance,
temperature) and recalculate. For critical analog circuits, a simulation with tolerances
(SPICE Monte Carlo) is a good second check.

## 4. Schematic review checklist

Sheet and documentation
- [ ] Title block complete on every sheet (title, number, revision, date, sheet x of y, drawn / approved).
- [ ] Block diagram, global notes, revision history on sheet 1; symbol standard stated.
- [ ] Every block framed and titled; signal flow left to right; supplies up, ground down.
- [ ] Every calculation written next to its circuit.

Connections
- [ ] Every IC compared with its datasheet pin table, **pin by pin** (number, name, function).
- [ ] No hidden power pins; every power pin connected and decoupled.
- [ ] Every unused pin marked no-connect or terminated as the datasheet requires.
- [ ] Junction dots at every T; no four-way junctions; no wire overlapping a pin.
- [ ] Every net name spelt the same everywhere (one name per net).
- [ ] UART TX to RX crossed exactly once; SPI MOSI/MISO (SDO/SDI) directions correct.
- [ ] I2C pull-ups present once per bus; addresses unique.
- [ ] Connector pinouts match the mating cable or board (check the mirror view).

Power
- [ ] Power budget done; every regulator ≤ 70 % at peak; heat calculated.
- [ ] Input protection: fuse, reverse polarity, TVS, bulk capacitor.
- [ ] Every rail has a source; enable pins defined; power sequencing per datasheets.
- [ ] Every voltage rating checked against the highest voltage the part can see (including spikes).

Behaviour at start-up and on faults
- [ ] Boot / strap pins at a defined level.
- [ ] Outputs (relays, motors, heaters) OFF during reset and programming (pull resistors).
- [ ] Broken sensor wire, shorted output and reversed supply give a safe result.

Interfaces
- [ ] Every external signal: protection (TVS / series R / clamp), filtering, isolation where needed.
- [ ] RS-485 / CAN termination selectable; bias on one node only.
- [ ] USB-C CC resistors; ESD arrays on data lines.

Parts
- [ ] All values from E-series; same value reused where possible.
- [ ] Derating table satisfied (section 2); worst case checked (section 3).
- [ ] Every part: footprint, manufacturer, MPN, datasheet; active and in stock; DNP marked.
- [ ] Test points on rails, ground, reset, boot, UART, key signals.

Safety
- [ ] Mains / hazardous areas enclosed and marked (IEC 60417-5036 symbol, voltage).
- [ ] Isolation barrier drawn and rated; nothing crosses it except isolating parts.
- [ ] Protective earth connections shown.

## 5. Common schematic mistakes

| Mistake | How it shows on the board | How to prevent |
|---|---|---|
| TX connected to TX | No serial communication | Name nets from the MCU's view; note the crossing |
| Symbol pin numbers do not match the package | Part works wrongly or burns | Check symbol pins against the datasheet for the exact package |
| Hidden power pins joined to the wrong net | Chip unpowered or two rails shorted | Show all power pins |
| Two labels with different names on one wire | One signal missing from the netlist | ERC; one name per net |
| Label typo (`+3V3` vs `+3.3V`) | Net not connected | Use power symbols from one library; check single-pin nets |
| Missing pull-up on open-drain / reset / I2C | Random behaviour, no communication | Review checklist |
| Floating boot pin | Board sometimes does not start | Defined level by resistor |
| MOSFET chosen by Vgs(th) | Hot MOSFET, weak drive | Choose by RDS(on) at the actual Vgs |
| Electrolytic or diode drawn reversed | Smoke, or circuit does nothing | Mark polarity; check against datasheet |
| Regulator enable left floating | Rail missing or unstable | Tie enable to input or a defined control |
| ADC input above its supply on overvoltage | MCU damaged or wrong readings | Divider at worst-case supply; clamp |
| Missing flyback diode | Driver dies, resets when relays switch | Diode on every coil |
| Connector mirrored | Cable plugs in but pins swapped | Note the view; check with the mating part |
| Wrong regulator feedback divider | Wrong output voltage, may damage loads | Calculate with Vref from the exact part; note it |
| Copying a module's circuit without its notes | Missing required parts (load caps, strap pins) | Follow the vendor hardware design guide line by line |

## 6. Outputs

| Output | Format | For |
|---|---|---|
| Schematic | PDF, vector, searchable text, one page per sheet | Review, service, archive |
| Netlist | Tool netlist / IPC-D-356 later from layout | Layout |
| BOM | CSV / XLSX: designators, qty, value, footprint, manufacturer, MPN, supplier PN, DNP | Purchasing, assembly |
| Design notes | `docs/design_notes.md`: calculations, worst case, decisions | The next engineer |
| Interface table | `docs/requirements.md` | Installers, firmware, test |
| Pin map for firmware | Table: MCU pin, net name, function, direction, active level | Firmware `pins.h` |

The pin map table is the bridge to the firmware: the same net names appear in the code.

## 7. Handover notes for layout

Write `docs/layout_notes.md` (or notes on the schematic) before layout starts:

- Placement: connectors and mechanical positions; parts that must be close (decoupling,
  crystal, regulator loops, protection at connectors); hot parts and where they may go.
- Net classes: power nets with current (`+24V_IN 2 A`), high-voltage nets with spacing, differential
  pairs with impedance (`USB 90 Ω`, `RS-485 pair`), RF 50 Ω nets, sensitive analog nets.
- Ground: one plane; where separate grounds join; isolation gaps and their creepage.
- Keep-outs: antenna areas, mounting hardware, high-voltage zones.
- Test points and their access side.

## 8. Revisions, ECOs and git

- Revision in the title block of every sheet; revision history on sheet 1 (rev, date, change, by,
  approved).
- After a release, every change is a new revision; changes on built boards are recorded as an ECO
  (engineering change order) with problem, fix on built boards, and schematic change.
- Schematic files of modern tools are text: commit them to git and review the diff together with
  a PDF of the changed sheets.
- Commit messages in plain words: `fix: add 10K pull-down on relay driver inputs`. No assistant or
  tool names in messages, notes or title blocks.
- Release: tag (`v1.2`), attach the PDF, BOM and netlist to the release.
