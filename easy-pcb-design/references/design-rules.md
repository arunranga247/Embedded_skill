# Design rules for embedded and industrial boards

Practical rules experienced hardware engineers follow, grouped by circuit block. Each rule has
a reason so it can be applied sensibly. Numbers are typical starting points; the datasheet of
the actual part always wins.

Contents
1. Power input and protection
2. Regulators
3. Decoupling and bulk capacitors
4. Microcontroller block
5. Ground plane and return paths
6. Field inputs (contacts, sensors)
7. 4-20 mA and analog inputs
8. Outputs: relays, solenoids, LEDs
9. RS-485, CAN, UART, I2C, USB
10. 4G / WiFi / RF
11. EMC and ESD
12. Thermal
13. Mechanical and connectors
14. Design for manufacturing (DFM) and assembly (DFA)
15. Design for test and service (DFT)
16. Silkscreen: making the board explain itself

---

## 1. Power input and protection

Order at the input connector, as close to the connector as possible:

```
 VIN --[fuse / PTC]--[reverse-polarity protection]--[TVS to GND]--[bulk cap]--> regulators
```

- **Fuse or PTC** sized for normal current plus margin; it protects the wiring and the board
  from fire when something shorts.
- **Reverse polarity:** a series Schottky diode (simple, loses ~0.4 V and gets warm) or a
  P-MOSFET / ideal-diode controller (no loss). Someone will connect it backwards.
- **TVS diode** with standoff voltage just above the maximum normal input (for a 24 V industrial
  supply, a 33 V standoff part such as the SMBJ33A family is common), placed right at the connector.
- Industrial 24 V lines can carry spikes and surges: add an LC or ferrite filter if the board
  must pass surge / EFT tests.
- Keyed, polarised power connector, with `+` and `-` printed next to it.

## 2. Regulators

- **LDO** (linear): simple and quiet, but wastes (Vin - Vout) x I as heat. 24 V to 3.3 V at 100 mA
  = 2.1 W, too hot for a small LDO. Use an LDO only for small drops or small currents.
- **Buck** (switching): efficient for big drops. Follow the datasheet layout exactly: the input
  capacitor, switch node and diode/FET form a "hot loop" that must be as small as possible.
  Keep the switch node copper small and away from analog and RF.
- Common pattern: 24 V -> buck -> 5 V -> LDO -> 3.3 V (quiet supply for MCU and analog).
- Check: input voltage rating with margin (TVS clamp voltage, not just the normal 24 V), output
  current with margin, thermal pad soldered with thermal vias.
- Add a power-good LED on each main rail (with a resistor sized for ~1-2 mA): technicians can see
  at once which rail is missing.

## 3. Decoupling and bulk capacitors

- One **100 nF** ceramic per IC supply pin, placed **as close as possible** to the pin, with a short
  via to the ground plane. Distance matters more than value.
- Bulk: 10 uF near each IC group, and 22-100 uF (or more) at the board input and regulator outputs.
- Ceramic capacitors lose capacitance under DC bias: a 10 uF 6.3 V 0603 part may give only ~3 uF
  at 5 V. Use a higher voltage rating or bigger case for bulk ceramics.
- Use X7R / X5R for decoupling (not Y5V / Z5U); C0G / NP0 for timing, filters and crystals.

## 4. Microcontroller block

- Follow the MCU's hardware design guide / application note (most vendors publish one: STM32
  "Getting started with hardware", ESP32 "Hardware design guidelines", RP2040 "Hardware design").
- **Crystal:** right next to the MCU, short equal traces, load capacitors per the formula in the
  crystal datasheet, ground under it, no other signals under or between.
- **Reset:** pull-up + 100 nF to ground, a reset button if space allows.
- **Boot / strapping pins:** pulled to the correct level with resistors, never left floating; note
  their function on the schematic (ESP32 GPIO0/2/12/15, STM32 BOOT0).
- **Programming / debug header:** SWD (SWDIO, SWCLK, GND, 3V3, NRST) or UART boot pins, using a
  standard pinout (for example the 10-pin 1.27 mm Cortex debug connector, or a TagConnect footprint).
- **Spare pins:** route a few to test pads; future you will need them.
- **Analog reference:** filter VDDA / VREF with ferrite or resistor + capacitor from the digital supply.

## 5. Ground plane and return paths

- One continuous ground plane (a whole layer on 4-layer boards; a mostly unbroken pour on the
  bottom of 2-layer boards). Every signal's return current flows in the plane right under the trace;
  a gap or slot under a trace forces a long return loop = noise and emissions.
- Do **not** split the ground into "analog" and "digital" islands unless the part's datasheet asks;
  instead, place analog and digital circuits in separate areas over one solid plane.
- Stitch top and bottom ground pours with vias every few millimetres, especially along board edges
  and around RF.
- Isolated circuits (isolated RS-485, opto-isolated inputs, mains) have their **own** ground,
  separated by the isolation gap; do not let the main ground plane cross it.

## 6. Field inputs (contacts, sensors)

Long cables from panels and pumps pick up noise and spikes. For each field input:

```
 Field contact ---[series R]---+---[opto-isolator LED]--- field supply (24 V)
                               |
                              [TVS / clamp]
 MCU side: opto transistor -> pull-up -> RC filter (e.g. 10k + 100 nF) -> MCU pin
```

- Opto-isolation (or at least series resistor + clamp + RC filter) on every input that leaves the box.
- A defined level when the wire is disconnected (pull-up or pull-down).
- An LED per input (optional, very helpful for technicians: "is the signal arriving?").

## 7. 4-20 mA and analog inputs

- Shunt resistor sized so 20 mA gives a voltage inside the ADC range with margin
  (150 ohm -> 3.0 V for a 3.3 V ADC; use 0.1% or 0.5% tolerance, low temperature drift).
- Protection: series resistor (100 ohm - 1 k) + clamp diodes / TVS to the rails, then an RC filter
  before the ADC pin.
- Sensor loop supply through a PTC or current limit so a shorted cable does not kill the 24 V supply.
- Route analog traces away from switching regulators and relay drivers; give the ADC its own quiet
  reference.

## 8. Outputs: relays, solenoids, LEDs

- Drive coils through a transistor or driver array (ULN2003 / ULN2803 or a MOSFET), never directly
  from an MCU pin.
- **Flyback diode** across every DC coil (built into ULN200x when COM is connected to the coil supply).
- Relay contact traces sized for the contact current (section 4 of standards.md), with mains spacing
  if they switch mains.
- Pull-down on driver inputs so relays stay OFF while the MCU is starting or being programmed.
- Contact snubber (RC or varistor) when switching inductive loads like contactor coils or solenoid valves.
- LED per relay showing "coil energised".

## 9. RS-485, CAN, UART, I2C, USB

- **RS-485:** A/B as a twisted pair on the board too (route together), TVS at the connector,
  termination 120 ohm selectable by a jumper (only the two cable ends terminate), bias resistors
  footprint (fit only one node on the bus), isolated transceiver for long cables or different
  grounds. Label A and B clearly (manufacturers disagree on which is +).
- **CAN:** 120 ohm split termination (2 x 60 ohm + capacitor) selectable, common-mode choke option, TVS.
- **UART:** label TX/RX from the MCU's view and cross them correctly at the connector; mistakes
  here are the most common bodge wire.
- **I2C:** pull-ups (4.7 k at 100 kHz, 2.2 k at 400 kHz typical), short traces, keep on-board.
- **USB:** 90 ohm differential pair, matched length, ESD protection array at the connector,
  no vias if possible, solid ground under it, CC resistors for USB-C (5.1 k to ground for a device).

## 10. 4G / WiFi / RF

- Use a **pre-certified module** and follow its hardware design guide exactly (antenna feed, ground,
  power). Copy the module maker's reference layout.
- **Power for 4G modems:** they draw ~2 A peaks during transmission. Dedicated regulator, at
  least 470-1000 uF low-ESR bulk capacitance near the module, wide short traces, many ground vias.
  Weak supply = random resets and lost network.
- **50 ohm antenna feed:** use the factory's impedance calculator with the real stackup (coplanar
  waveguide with ground is common); keep it short and straight; pi-matching network footprint
  (0 ohm + two DNP) for tuning.
- **Antenna keep-out:** no copper on any layer, no components, no ground pour under a PCB antenna's
  keep-out area, as given in the module datasheet; place the antenna at the board edge, away from
  metal and batteries.
- SIM card holder close to the module, with ESD protection on SIM lines.

## 11. EMC and ESD

- TVS / ESD diodes at every connector, placed **at** the connector with the shortest path to ground.
- Small current loops: signal and its return close together; decoupling right at the pins.
- Slow down edges where speed is not needed (series 22-100 ohm on fast outputs, slew-rate settings).
- Filter every cable that leaves the box (ferrite bead + capacitor) - cables are antennas.
- Metal enclosure or shield: connect to chassis ground at the connector area, one well-defined point.
- Keep clock and switching nodes away from board edges and connectors.

## 12. Thermal

- Estimate heat for every regulator, resistor and driver (P = V x I or I^2 x R) and write it on the
  schematic note. More than ~0.5 W in a small part needs copper area and thermal vias.
- Exposed pads soldered to copper with a via grid to an inner or bottom copper area.
- Hot parts away from electrolytic capacitors (their life halves for every ~10 degC hotter) and from
  temperature sensors.
- Resistor power rating: use at most ~50-60% of the rated power for long life.

## 13. Mechanical and connectors

- Start from the enclosure drawing; place mounting holes and connectors first and lock them.
- Mounting holes: 3.2 mm for M3, with a keep-out ring; connect to ground or leave isolated as
  the enclosure design requires (decide and write it down).
- Pluggable terminal blocks for field wiring (unplug the board without unscrewing every wire),
  different pitch or keying for different voltages so plugs cannot be swapped.
- Polarity and pin numbers printed next to every connector; pin 1 marked.
- Heavy parts (transformers, big relays, connectors that are pulled) need through-hole pins or
  mechanical support.

## 14. Design for manufacturing (DFM) and assembly (DFA)

- Stay inside the factory's standard capability (cheaper, faster, fewer defects).
- Parts on one side if possible (one reflow pass); tall and through-hole parts on the top side.
- At least 0.5 mm between SMD parts for machine assembly (more around parts that need rework);
  consistent orientation of polarised parts (all diodes the same direction where possible).
- 3 fiducials (1 mm copper dot, 2 mm mask opening) on the board or panel for machine assembly.
- Polarity marks visible after placement (outside the part outline).
- Panelisation (if the factory does not do it): rails 5 mm with tooling holes and fiducials,
  V-score for straight edges, mouse bites (tab routing) for odd shapes; keep parts and copper
  away from the break lines.
- Avoid tiny parts (0201, fine-pitch BGA) unless required: they raise cost and hand-repair difficulty.

## 15. Design for test and service (DFT)

- Test point on every power rail, ground, reset, boot pins, UART TX/RX and key signals (1-1.5 mm
  pads, labelled on silkscreen). Ground test points near each block for the probe clip.
- Status LEDs: power rails, MCU heartbeat, network, error.
- Programming header reachable when the board is in the enclosure.
- Jumpers / 0 ohm resistors to cut a block off for debugging (for example the modem supply).
- Space for a bodge wire near likely-to-change areas is not shameful; it is experience.

## 16. Silkscreen: making the board explain itself

- Board name, revision, date, and a QR code or URL to the documentation.
- Connector functions (`24V IN`, `RS-485 A B GND`, `PUMP RUN`), pin 1 and polarity.
- Reference designators readable (1 mm height or more) and next to their parts; if space is short,
  provide an assembly drawing PDF instead.
- Warning areas (`DANGER: 230 V`) with a line around the high-voltage zone.
- Jumper meanings (`J5 ON = 120R termination`).
