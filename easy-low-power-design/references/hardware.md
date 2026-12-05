# Low-power hardware: power tree, parts, batteries, pulses, harvesting

Part numbers below are examples of a class of part; check the current datasheet for the exact
values at your voltage and temperature.

Contents
1. The power tree drawing
2. Regulators: quiescent current first
3. Switching loads off
4. Current that flows through resistors
5. Sensors, memories and other chips
6. Leakage and hidden paths
7. Choosing the battery
8. Pulse loads and buffer capacitors
9. Measuring the battery voltage
10. Brown-out and power-on
11. Energy harvesting
12. Schematic review checklist for low power

---

## 1. The power tree drawing

Draw it before the schematic (`docs/power/power_tree.md`), with the sleep current of each block:

```
 ER14505 3.6 V 2.6 Ah
   |
   +-- reverse protection (P-MOSFET, 0 uA)
   |
   +-- MCU + radio, direct from battery (2.0-3.6 V)          sleep 1.8 uA
   |
   +-- TPS7A02 3.0 V LDO, Iq 25 nA ---- level sensor          off in sleep (load switch)
   |
   +-- load switch (GPIO) ------------- battery divider       0 uA when off
   |
   +-- 470 uF low-leakage buffer for radio pulses             leakage < 0.1 uA
                                                  Total sleep budget: 2.0 uA
```

Mark for each load: always on / switched / in its own sleep mode, and who switches it.

## 2. Regulators: quiescent current first

| Type | Example parts | Quiescent current (about) | Use |
|---|---|---|---|
| Classic LDO | AMS1117, LM1117 | 5 mA | Never in battery products |
| General LDO | AP2112 | 55 uA | Mains or rechargeable products only |
| Low-Iq LDO | MCP1700, XC6206 | 1-2 uA | Coin-cell and AA products |
| Nano-power LDO | TPS7A02 | 25 nA | When every nA counts |
| Nano-power buck | TPS62840 | 60 nA | Battery voltage well above the load voltage, higher currents |
| Nano-power buck-boost | TPS63900 | 75 nA | Battery voltage crosses the load voltage (Li-SOCl2 to 3.3 V, 2 x AA) |
| No regulator | - | 0 | MCU and radio run over the whole battery range (often the best) |

Rules:
- At sleep currents of a few uA, the regulator's **quiescent current** matters more than its
  efficiency. At radio currents of tens of mA, the **efficiency** matters. Pick a part that is
  good at both, or run the MCU straight from the battery.
- An LDO wastes (Vin - Vout) / Vin of the load power; a buck converter has its own losses at
  light load; read the efficiency curve at **your** sleep current, not only at 100 mA.
- Many MCUs and radios have an internal DC-DC converter: enable it in firmware and fit the
  inductor it needs; it often halves the active current.
- Enable pins of regulators: tied so that the off state really is off (check the shutdown
  current, not only the quiescent current).

## 3. Switching loads off

- Load switch (example class: TPS22916, nA off-leakage) or a P-MOSFET high-side switch driven
  by a GPIO, for sensors, displays, GPS, external flash.
- A GPIO can supply small loads directly (check the pin current limit and the voltage drop),
  with a 100 nF capacitor at the load; turn it on early enough for the load to start.
- After switching a rail off, set all signal pins to that chip low or to analog/high
  impedance, otherwise the chip is **back-powered** through its I/O protection diodes (section 6).
- Inrush: a switched rail with large capacitors pulls a current pulse from the battery when
  turned on; use a slow-turn-on load switch or limit the capacitance.

## 4. Current that flows through resistors

| Circuit | Current in sleep | Fix |
|---|---|---|
| 10 k pull-up held low (button pressed, open-drain output low) | 3.3 V / 10 k = 330 uA | Larger value (100 k - 1 M), or enable the internal pull-up only when reading, or pull-up to a switched rail |
| I2C pull-ups 4.7 k when the bus is idle | 0 (lines high) | OK if the bus stays idle high; if the slave rail is off, pull-ups must go to the same switched rail |
| Battery divider 100 k + 100 k from 3.6 V | 18 uA | Switch the divider (section 9) |
| LED indicator 1 mA, 10 ms every 10 s | 1 uA average | Shorter flash, lower current with a high-efficiency LED, or flash only on demand |
| Power-on LED | 1-5 mA | Remove on battery products |
| Reference / bias divider for an op-amp | V / R total | Switch with the sensor, or use a nano-power reference |

Search the schematic for every resistor between a rail and anything that can be low in sleep.

## 5. Sensors, memories and other chips

| Part | Trap | Fix |
|---|---|---|
| SPI NOR flash | Standby 10-50 uA | Send the deep power-down command (often 1 uA or less), or switch it off |
| SD card | 100 uA to mA when idle | Switch its supply off |
| Sensors (accelerometer, pressure, humidity) | Default mode is "continuous" | Configure one-shot or low-power mode, or switch off |
| GPS / GNSS | Tens of mA while searching | Backup supply for fast hot start, switch main supply off |
| Cellular module | Leakage through UART and power-key pins | Follow the module's power-down sequence; UART pins low when it is off |
| USB-serial chip (CH340, CP2102, FT232) | Up to several mA from the battery | Power it from VBUS only |
| RS-485 / CAN transceiver | Hundreds of uA when enabled | Shutdown or standby pin |
| Op-amp / instrumentation amplifier | Tens to hundreds of uA | Switched supply or a nano-power op-amp |
| Real-time clock chip | Usually under 1 uA | Fine to keep on |

## 6. Leakage and hidden paths

- **Back-powering:** a switched-off chip powered through its input protection diodes from a
  driven GPIO or a pull-up. Symptoms: rail does not fall to 0 V when "off", random higher
  current. Fix: drive those pins low or set them to analog when the rail is off.
- **Floating inputs:** a CMOS input in the middle of the supply range draws through both
  transistors (tens of uA, varies with hand nearby). Every input must be driven, pulled, or set
  to analog mode in the MCU.
- **Capacitors:** aluminium electrolytic and some tantalum capacitors leak uA; use ceramic or
  low-leakage polymer types for bulk capacitors, and check the leakage specification.
- **Protection diodes and TVS:** leakage rises with temperature (check at the maximum).
- **Board contamination:** flux residue and humidity leak on high-impedance nodes (100 k and
  above). Clean the boards and consider conformal coating for outdoor products.
- **Reverse-polarity diode:** a series Schottky has high reverse leakage when hot and drops
  voltage; a P-MOSFET reverse protection drops less and leaks less.

## 7. Choosing the battery

| Chemistry / example | Nominal | Capacity (about) | Self-discharge per year | Strengths | Watch out for |
|---|---|---|---|---|---|
| Li-MnO2 coin, CR2032 | 3.0 V | 225 mAh | ~1 % | Small, cheap | High internal resistance (10-30 ohm and rising): pulses above a few mA need a buffer capacitor |
| Li-MnO2 coin, CR2477 | 3.0 V | 1000 mAh | ~1 % | Larger coin | Same pulse limits |
| Alkaline AA (2 in series) | 3.0 V | 2000-2800 mAh at low drain | 2-3 % | Cheap, everywhere | Poor at cold and high pulses; leaks when old |
| Li-FeS2 AA (2 in series) | 3.0 V | ~3000 mAh | under 1 % | Good cold and pulse performance | Price |
| Li-SOCl2 bobbin AA, ER14505 | 3.6 V | ~2600 mAh | under 1 % | 10-20 year life, wide temperature | Low pulse current; **passivation** (voltage dip at first pulse after storage); hybrid layer capacitor packs for pulses |
| Li-SOCl2 D, ER34615 | 3.6 V | ~19000 mAh | under 1 % | Very long life meters and sensors | Same as above |
| Li-ion 18650 | 3.6-3.7 V | 2500-3500 mAh | 2-3 % per month plus protection circuit | Rechargeable, high current | Needs protection and charging rules, IEC 62133-2, UN 38.3 |
| LiPo pouch | 3.7 V | 100-5000 mAh | similar to Li-ion | Thin shapes | Swelling, mechanical protection, same safety rules |

Derating for the budget:
- Use 70-85 % of the rated capacity for the cut-off voltage of your circuit, the load profile
  and the temperature (cold reduces capacity strongly, especially alkaline).
- Add self-discharge over the life (a 10 year product loses 10 % or more of a 1 %/year cell).
- Keep a design margin of 20 % on the final result.

## 8. Pulse loads and buffer capacitors

A radio transmit or a motor start draws a pulse. The battery voltage falls by I x R_internal,
and the internal resistance rises at cold and near end of life.

```
 Battery (Vbat, R_int) --+-- [R_charge optional] --+-- load (pulse I for t)
                                                    |
                                                   === C buffer (low leakage, low ESR)
```

- Check: Vbat_end - I x R_int(cold, end of life) must stay above the brown-out level and the
  radio's minimum voltage. `battery_life.py --vmin` does this check.
- Buffer capacitor so the capacitor supplies the pulse: C >= I x t / dV, where dV is the
  allowed drop. Example: 30 mA for 50 ms with 0.5 V allowed: C >= 3000 uF (a supercapacitor or
  a hybrid layer capacitor; for 10 mA for 2 ms: 40 uF, a ceramic capacitor is enough).
- Choose low leakage: the capacitor leaks all the time; 1 uA of leakage can be bigger than the
  whole sleep budget.
- For coin cells, a series resistor (for example 100 ohm) between the cell and a large
  capacitor limits the recharge current, as some coin cell makers recommend; wait long enough
  between pulses for the capacitor to recharge.
- Li-SOCl2: passivation makes the first pulse after storage dip lower; the cell maker's hybrid
  layer capacitor or a buffer capacitor solves it.

## 9. Measuring the battery voltage

- Switched divider: a P-MOSFET above the divider, or an N-MOSFET below it, driven by a GPIO; turn
  on, wait for settling, measure, turn off.
- High-value divider (for example 1 M + 1 M) with 100 nF at the ADC input: low current but slow
  and less accurate; check the ADC input requirements.
- MCU running directly from the battery: measure VDD with the internal reference (VREFINT on
  STM32, VDD channel on nRF) and no divider at all.
- Measure **under load** (just after a radio pulse) for the low-battery decision: the resting
  voltage of lithium cells stays flat until the end, so only the loaded voltage gives warning.

## 10. Brown-out and power-on

- Brown-out reset level above the minimum voltage for flash write and the radio; do not write
  flash when the voltage is near that level.
- When the battery is nearly empty, stop the radio before the MCU (radio pulses pull the
  voltage lower and can cause reset loops); keep only the alarm function and the warning.
- Slow battery insertion and contact bounce: the power-on reset must handle a slow and noisy
  ramp; test it.

## 11. Energy harvesting

| Source | Typical power (about) | Notes |
|---|---|---|
| Indoor solar cell (office light) | 10-100 uW per cm2 | Use amorphous silicon or cells rated for indoor light |
| Outdoor solar | 10 mW per cm2 in sun | Size for winter and cloudy days, plus storage for nights |
| Thermoelectric (TEG) | uW to mW depending on temperature difference | Needs a step-up converter that starts at tens of mV |
| Vibration (piezo, electromagnetic) | uW to mW at a fixed frequency | Machine-mounted sensors |

- Harvester ICs (examples: BQ25570, AEM10941, LTC3588) do cold start, maximum power point
  tracking and storage management.
- Storage: supercapacitor (leakage and voltage range), rechargeable lithium cell (charge
  temperature limits) or LTO cells for wide temperatures.
- The energy budget must close over the worst week (shortest days, dirty panel), not on average.
- The firmware must handle "not enough energy": skip measurements, slow the reporting, keep the
  safety function.

## 12. Schematic review checklist for low power

- [ ] Power tree drawn with the sleep current of every block; total meets the budget.
- [ ] No classic LDO; regulator quiescent and shutdown currents checked.
- [ ] Every load that is not needed in sleep is switched off or in deep power-down.
- [ ] No resistor current in sleep (pull-ups, dividers, LEDs, references).
- [ ] No back-powering paths; every MCU input defined; no floating inputs on external chips.
- [ ] Low-leakage bulk capacitors; TVS and diode leakage checked at the highest temperature.
- [ ] Pulse current checked against the battery resistance at cold and end of life; buffer capacitor sized.
- [ ] Battery voltage measurement uses no current in sleep and works under load.
- [ ] Brown-out level set; charge protection for primary lithium; protection for rechargeable lithium.
- [ ] Test points to measure the current of the whole board and of each switched rail.
