# Circuit blocks: how to calculate every value

Each block gives the formula, a worked example, the worst-case check and the usual mistakes.
Always follow the part's datasheet first; these are the standard methods behind it.
Use `scripts/e_series.py` to turn a calculated value into a standard value.

Contents
1. Worst case and tolerances (read first)
2. LED series resistor
3. Voltage divider and ADC scaling
4. Pull-up and pull-down resistors
5. I2C pull-ups
6. RC filter and debounce
7. NPN transistor switch
8. MOSFET switch
9. Relay and coil drivers
10. Opto-isolated input
11. 4-20 mA input
12. Crystal load capacitors
13. Regulator output setting and power
14. Decoupling and bulk capacitors
15. Fuse
16. TVS diode
17. Reverse polarity protection
18. RS-485 termination and fail-safe bias
19. USB-C (device)
20. Reset and boot pins
21. Power budget table

---

## 1. Worst case and tolerances (read first)

A circuit must work at every combination of:
- supply minimum and maximum (including spikes and battery end-of-life),
- part tolerance (1 %, 5 %, 10 %, 20 %; capacitors often -20 % / +80 % or worse with DC bias),
- temperature range (resistor drift, LED Vf, transistor gain, MOSFET RDS(on) rising when hot),
- ageing (optocoupler CTR falls; electrolytic capacitance falls).

Method: calculate the value at nominal, then check the result with each input at its worst
end. Write the worst case in the note: `3.00 V nominal, 2.94-3.06 V worst case (1 % parts)`.

## 2. LED series resistor

```
R = (Vsupply - Vf) / I_led          P = I_led^2 x R
```

Example: 3.3 V GPIO, red LED Vf 2.0 V, 2 mA (enough for an indicator with modern LEDs):
R = (3.3 - 2.0) / 0.002 = 650 Ω -> **680R** (E12). P = 0.002² x 680 = 2.7 mW.

- Check the GPIO current limit (often 8-20 mA per pin and a total per port).
- Blue / white LEDs have Vf around 2.8-3.2 V: at 3.3 V the current varies a lot; drive them from
  5 V through a transistor, or accept low brightness.
- `python scripts/e_series.py --led --vsupply 3.3 --vf 2.0 --current 0.002`

## 3. Voltage divider and ADC scaling

```
Vout = Vin x R2 / (R1 + R2)          (R1 top, R2 bottom)
R1 = R2 x (Vin / Vout - 1)
```

Example: measure 0-24 V (30 V max) with a 3.3 V ADC, 3.0 V at 24 V:
R1 = 100K, R2 = 14K3 (E96) -> 24 x 14.3 / 114.3 = **3.00 V**; at 30 V -> 3.75 V, so add a clamp
(Schottky to +3V3 or a series resistor into the pin with the MCU's limits checked).

- Source impedance: many ADCs want under ~10 kΩ, or add 10-100 nF from the ADC pin to ground so
  the sample capacitor charges from the capacitor.
- Divider current = Vin / (R1 + R2): keep it small for battery devices (100K-1M), larger for noise
  immunity in industrial ones (10K-100K).
- 1 % resistors: worst-case ratio error about ±2 %. Use 0.1 % parts or software calibration for
  better accuracy.
- `python scripts/e_series.py --divider --vin 24 --vout 3.0 --series E96`

## 4. Pull-up and pull-down resistors

- Default **10K** for buttons, enable pins, chip selects and boot pins at 3.3-5 V.
- Lower (1K-4K7) for long wires or noisy places; higher (47K-100K) for battery devices.
- Check the input leakage: V drop = I_leak x R must stay far below the logic threshold margin.
- Open-drain / open-collector outputs need a pull-up on the **receiving** side's supply voltage.
- Every pin that sets a state at power-up (boot, enable, relay driver input) gets a defined
  pull-up or pull-down. Never rely on an internal pull that only exists after firmware starts.

## 5. I2C pull-ups

From the I2C specification (NXP UM10204):

```
R_min = (Vdd - V_OL max) / I_OL        = (3.3 - 0.4) / 3 mA = 967 Ω
R_max = t_r / (0.8473 x C_bus)
  Standard mode 100 kHz: t_r = 1000 ns -> with 200 pF bus: 5.9 kΩ
  Fast mode     400 kHz: t_r =  300 ns -> with 200 pF bus: 1.77 kΩ
```

Typical choice: **4K7** at 100 kHz, **2K2** at 400 kHz on a short on-board bus. One pair of
pull-ups per bus (modules often have their own; count them, since parallel pull-ups add up).

## 6. RC filter and debounce

```
fc = 1 / (2 x pi x R x C)          time constant tau = R x C
```

- 10K + 100n -> fc = 159 Hz, tau = 1 ms: good for a slow contact input before a Schmitt input.
- Mechanical contact bounce lasts typically 1-10 ms; use tau about 1-5 ms plus software debounce.
- ADC anti-alias: fc well below half the sampling rate.
- A plain RC needs a Schmitt-trigger input (or a Schmitt buffer) for slow edges.

## 7. NPN transistor switch

```
Ib = (Ic / hFE_min) x 2 to 5 (overdrive for saturation)
Rb = (V_gpio - Vbe) / Ib           Vbe ~0.7 V
```

Example: 50 mA load, hFE_min 100, 3.3 V GPIO: Ib = 0.5 mA x 3 = 1.5 mA, Rb = 2.6 / 0.0015
= 1733 Ω -> **1K8**. Add 10K-47K base to emitter so it stays off when the pin floats.

## 8. MOSFET switch

- Choose by **RDS(on) specified at your gate voltage** (2.5 V or 4.5 V for logic-level parts).
  Vgs(th) is only where it *starts* to conduct, not where it is fully on.
- Power loss = I² x RDS(on) (use the hot value, about 1.5x the 25 °C figure).
- Gate resistor 22-100 Ω (limits ringing and GPIO current); **100K gate pull-down** so the
  MOSFET is off during reset and programming.
- Low-side N-MOSFET for loads to the supply; high-side needs a P-MOSFET (with a driver transistor
  if the load voltage is above the GPIO voltage) or a high-side switch IC.
- Check Vds rating >= 1.5 x the maximum supply plus inductive spikes, and Vgs max.

## 9. Relay and coil drivers

```
I_coil = V_coil / R_coil           (24 V, 1.2 kΩ coil -> 20 mA)
```

- Driver: transistor / MOSFET per coil, or a ULN2003 / ULN2803 array (500 mA per channel peak;
  check the total package dissipation when many channels are on together).
- **Flyback diode** across every DC coil (a ULN200x has them inside when COM goes to the coil supply).
- A plain diode makes the relay release slowly; for fast release use diode + Zener in series.
- Input pull-down so the relay stays off at power-up.
- Contacts: rated for the load current and voltage, AC or DC (DC ratings are much lower), with an
  RC snubber or varistor for inductive loads.

## 10. Opto-isolated input

```
I_F = (V_in - V_F) / R             P_R = I_F^2 x R
Output side: I_C needed = Vcc / R_pullup  must be < CTR_min x I_F x 0.5 (ageing margin)
```

Example: 24 V input (30 V max), V_F 1.2 V, I_F 5 mA: R = 22.8 / 0.005 = 4560 Ω -> **4K7**.
P at 30 V = (28.8 / 4700)² x 4700 = 0.18 W -> use a **0.5 W** part (or two 0805 in series, which
also helps surge withstand). Output: 3.3 V / 10K = 0.33 mA; CTR_min 50 % x 4.9 mA x 0.5 = 1.2 mA OK.

- Reverse diode across the opto LED (or a bidirectional opto) if the input can be reversed or AC.
- Check the input still turns ON at the minimum input voltage (18 V for a 24 V system).

## 11. 4-20 mA input

```
V_shunt = I x R_shunt              150 Ω: 4 mA -> 0.60 V, 20 mA -> 3.00 V
P = I^2 x R = 0.02^2 x 150 = 60 mW
```

- Shunt **0.1 %, low drift** (25 ppm/°C or better), at least 0.25 W.
- Fault detection per NAMUR NE 43: a signal **3.6 mA or below** or **21 mA or above** means a sensor
  or wiring fault; below about 1 mA usually means a broken wire.
- Protection: PTC or current limit on the loop supply, TVS at the terminal, series resistor
  (100R-1K) and clamp before the ADC, RC filter.
- Check the loop voltage budget: supply >= sensor minimum + V_shunt max + cable drop.

## 12. Crystal load capacitors

```
C1 = C2 = 2 x (CL - C_stray)       C_stray ~ 3-5 pF (pins + traces)
```

Example: crystal CL = 12.5 pF, stray 4 pF -> 2 x 8.5 = 17 pF -> **18p** (E12) C0G.
Use C0G / NP0 capacitors. Check the MCU's oscillator gain margin with the crystal's ESR
(ST AN2867, Espressif and other vendor guides explain the check).

## 13. Regulator output setting and power

Adjustable regulator:
```
Vout = Vref x (1 + R_top / R_bottom)
```
Example: Vref 0.8 V, Vout 3.3 V -> R_top / R_bottom = 3.125: `e_series.py --divider --vin 3.3 --vout 0.8`.
Keep the divider current well above the FB pin bias current (datasheet suggests values).

Linear regulator (LDO) heat:
```
P = (Vin - Vout) x I_out           Tj = Ta + P x theta_JA
```
Example: 12 V -> 3.3 V at 150 mA: P = 1.3 W; SOT-223 theta_JA ~60 °C/W on a small pad ->
Tj = 50 + 78 = 128 °C at 50 °C ambient: too hot -> use a buck regulator first.

Check: dropout at the minimum input, input voltage rating above the TVS clamp, output capacitor
type and value required for stability (some LDOs need ESR in a range).

## 14. Decoupling and bulk capacitors

- **100n** X7R per supply pin, close to the pin; plus **1u-10u** per IC or group.
- Follow the IC datasheet's list (MCUs, radios and regulators list exact values).
- Bulk at the input: absorbs load steps and cable inductance; 4G modems need 470-1000 µF low-ESR.
- Ceramic DC bias: a 10 µF 6.3 V 0603 part can give 3-4 µF at 5 V. Use a higher voltage rating or
  larger case for bulk ceramics.

## 15. Fuse

- Rated current >= normal current / 0.75 (typical room-temperature derating; check the fuse maker's
  derating curve for your ambient temperature).
- Voltage rating >= the circuit's maximum voltage; breaking capacity >= the prospective short-circuit
  current (very important on mains and batteries).
- Inrush: the fuse I²t rating must be higher than the inrush pulse (capacitor charging), with margin.
- PTC resettable fuses: hold current at your maximum temperature; trip time and resistance cause a
  voltage drop.

## 16. TVS diode

- **V_RWM (standoff)** >= the maximum normal voltage (30 V max on a 24 V system -> 33 V standoff).
- **V_C (clamping voltage at peak current)** <= the absolute maximum rating of everything protected.
- Peak pulse power for the expected surge (SMBJ 600 W, SMCJ 1500 W classes).
- Unidirectional for DC rails; bidirectional for signals that swing both ways (RS-485, CAN, AC).
- Signal lines (USB, Ethernet): low-capacitance ESD arrays, not large power TVS diodes.

## 17. Reverse polarity protection

| Method | Loss | Notes |
|---|---|---|
| Series Schottky diode | ~0.3-0.5 V, P = Vf x I | Simplest; warm at > 1 A |
| P-MOSFET, drain to input, source to load, gate to GND via 10K | I² x RDS(on) | Zener 12-15 V gate-source if Vin > Vgs max |
| Ideal-diode controller + N-MOSFET | Very low | Also blocks back-feed; for high currents |
| Diode across input + fuse | None in normal use | Blows the fuse when reversed; only with a fuse |

## 18. RS-485 termination and fail-safe bias

- **120R** across A-B at the **two ends** of the cable only (jumper-selectable on each board).
- Fail-safe bias (when no driver is active the bus must read idle): pull-up on A, pull-down on B,
  on **one** node only. The differential voltage must stay >= 200 mV with both terminators (60 Ω):

```
Vdiff = Vcc x 60 / (60 + 2 x R_bias) >= 0.2 V
  5 V:   R_bias <= 720 Ω  -> 680R
  3.3 V: R_bias <= 465 Ω  -> 390R
```

  Or use a transceiver with built-in fail-safe receivers (then bias is not needed).
- TVS on A and B, isolated transceiver for long cables between buildings or different grounds.

## 19. USB-C (device)

- **5K1** from each CC pin (CC1 and CC2, separate resistors) to GND: tells the host this is a
  device wanting 5 V (USB Type-C specification). Without them, a USB-C charger gives no power.
- ESD array on D+/D- and CC; VBUS TVS; D+/D- as a 90 Ω differential pair (layout note).
- Both D+ pins and both D- pins of the receptacle connected together for flip support.

## 20. Reset and boot pins

- Reset: pull-up (often internal) + 100n to GND, optional button to GND, a test point. Check the
  vendor guide (some MCUs specify exact values).
- Boot / strapping pins: fixed level by resistor (10K), never floating, a test point or button
  for programming mode; name the function in a note (`BOOT0 low = run from flash`).
- Supervisor IC for supplies that ramp slowly or sag (brown-out), if the MCU's own brown-out
  detector is not enough.

## 21. Power budget table

Keep this table on sheet 1 or in `docs/requirements.md`:

| Rail | Source | Load | Typical | Peak | Notes |
|---|---|---|---|---|---|
| +24V_IN | Panel PSU | Board total | 180 mA | 1.1 A | 4 relays on + modem transmitting |
| +5V | Buck U2 (2 A) | Relays 4 x 70 mA, LDO | 340 mA | 400 mA | 20 % of buck rating |
| +3V3 | LDO U3 (500 mA) | MCU 40 mA, sensors 20 mA | 60 mA | 120 mA | LDO P = 1.7 V x 0.12 A = 0.2 W |
| +3V8 | Buck U4 (3 A) | 4G modem | 50 mA | 2.0 A | 470u + 100u at the module |

Every regulator should run at **70 % or less** of its rating at peak, with heat checked.
