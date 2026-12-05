# Measuring current, finding the floor, validating battery life

Contents
1. Measurement tools
2. Bench setup
3. Measurement procedure
4. Finding a high sleep current (divide and conquer)
5. Culprit table
6. Validation tests
7. Power report template

---

## 1. Measurement tools

| Tool | Good for | Limits |
|---|---|---|
| Power analyzer / source-measure unit for embedded (examples: Nordic Power Profiler Kit II, Joulescope, Otii Arc, Keysight / Qoitech units) | Sleep floor and pulses in one log, charge per event, export to CSV | Check its range switching speed, sample rate and voltage burden in its datasheet |
| Shunt-amplifier probe (example: uCurrent type) + oscilloscope | Pulse shapes, quick look | Manual ranges; calculate charge yourself |
| Shunt resistor + oscilloscope | Radio pulses (mA range) | Too little signal for uA sleep currents |
| Digital multimeter in the current range | Static sleep current only | Slow; misses pulses; burden voltage can cause resets when the device wakes; use a bypass switch across it during start and radio |
| Mains power meter (accurate at low power) | Standby power per IEC 62301 | Needs a meter rated for low power; follow the stability and averaging rules |

## 2. Bench setup

- Supply the board from the power analyzer at the **battery voltage**, in place of the battery
  (also test at the end-of-life voltage).
- **Disconnect the debugger** (SWD / JTAG) and USB. Power-cycle after disconnecting: some chips
  keep the debug domain on until a power-on reset.
- Release build, the same as production; no debug-in-sleep options, no UART console attached
  (a connected USB-serial adapter can back-power the board through the TX/RX lines).
- Board as in the product: no development-board extras (power LED, USB-serial chip, extra
  regulator). Development kits often have jumpers to measure only the chip: use them, but also
  measure the real board.
- Same temperature as the budget (and later the extremes).
- Note analyzer settings in the report: range, sample rate, duration.

## 3. Measurement procedure

1. Record at least several full cycles (for example 2 hours for a 15 min measurement and an
   hourly uplink), at the highest sample rate the tool can store.
2. Export to CSV and run:
   ```
   python scripts/current_log.py capture.csv --capacity 2600 --usable 0.8
   ```
   It reports the average current, the sleep floor, peaks, each kind of wake event with its
   charge, and a profile you can paste into `docs/power/profile.txt`.
3. Compare with the budget line by line: sleep floor, charge per measurement, charge per radio
   message, number of events.
4. Fix the largest difference, measure again. Keep the old captures (named with date and
   firmware version) to compare.

## 4. Finding a high sleep current (divide and conquer)

Expected floor = MCU deep sleep (datasheet, with RTC) + regulator quiescent + every chip that
stays powered (in its sleep mode) + leakage of capacitors and protection. If the measurement is
clearly higher:

1. **Debug and USB** really disconnected, power-cycled? Measure again.
2. **Firmware with only sleep:** a test build that sets up the pins and goes straight to the
   deepest sleep. If the current is now right, the difference is in your firmware (a
   peripheral, a pin state, a timer waking up). If not, it is hardware.
3. **Hardware:** remove loads one by one (0 ohm links, jumpers, cut traces on a test board) or
   measure each switched rail. Start with the parts that the budget says are biggest.
4. **Pins:** measure the voltage of every MCU pin in sleep: anything near half the supply is
   floating; anything driving a powered-off chip is back-powering.
5. **Thermal camera or touch test** only for large currents (mA); for uA use the rail-by-rail
   method.
6. **Wake-ups:** if the "floor" shows short spikes, the device is waking up: read the wake
   counters and check timers, SysTick, pending interrupts.

## 5. Culprit table

| Symptom (sleep current) | Usual cause | Fix |
|---|---|---|
| Hundreds of uA to mA, drops after power cycle without probe | Debugger connected / debug domain on | Disconnect, power-cycle, disable debug-in-sleep |
| Several mA on a development board | Power LED, USB-serial chip, board regulator | Measure the real board, or remove them |
| Tens of uA, changes with a hand near the board | Floating input | Pull it or set it to analog |
| Exactly V / R (for example 330 uA at 3.3 V) | Pull-up held low, divider always on | Larger value, switched divider |
| 10-50 uA extra | External SPI flash in standby | Deep power-down command |
| Higher at the beginning, falls over minutes | Capacitors charging / dielectric absorption, Li-SOCl2 behaviour | Measure after it settles; use low-leakage capacitors |
| Rail does not reach 0 V when switched off | Back-powering through I/O pins | Drive those pins low / analog when the rail is off |
| Regular spikes every 1 ms | SysTick or an RTOS tick still running | Suspend tick, tickless idle |
| Regular spikes at a fixed rate | A timer, a sensor interrupt, a watchdog refresh wake | Check wake counters; lengthen or remove |
| Much higher when hot | Normal leakage rise of CMOS, TVS diodes, capacitors | Budget at the highest temperature; choose parts with low leakage specs |
| Average much higher than floor plus planned events | Radio retries, long connection times, network not available | Count tries and radio-on time; limit them |
| Device resets when the radio sends from an old battery | Battery resistance too high for the pulse | Buffer capacitor, lower TX power, battery with lower resistance |

## 6. Validation tests

| Test | How | Pass |
|---|---|---|
| Budget match | Measured profile in `battery_life.py` | Life meets the target with 20 % margin |
| Hot | Sleep floor at the highest temperature in a chamber | Still inside the budget used for the hot case |
| Cold | Battery capacity derated for the coldest temperature; radio pulse at cold battery resistance | Life and pulse check pass |
| End of life | Adjustable supply at the cut-off voltage + series resistor equal to the aged battery's internal resistance | Radio, flash write, alarm all work; no reset loop |
| Low-battery warning | Lower the supply step by step under the real load profile | Warning at the planned level; time left matches the plan |
| Brown-out | Ramp the supply slowly down to 0 and up again, and with fast drops | Clean reset, no corrupted data, outputs safe |
| Alarm latency | Trigger the alarm from the deepest sleep | Within the limit in the requirements |
| Soak | 3-7 days on the analyzer or with counters | Wake count and average current as planned |
| Accelerated life | Shorten all periods by a factor (for example x60) and run a full battery down | Charge used matches the budget, all safety functions work to the end |

## 7. Power report template

```
# Power report - <product> <hardware rev> <firmware version>

## Requirements
Battery, life target and margin, temperature range, latency limits, low-battery plan.

## Power tree
(drawing) with sleep current per block.

## Power states
(state machine drawing and table)

## Budget versus measurement
| Item | Budget | Measured | Difference | Note |
|---|---|---|---|---|
| Sleep floor | 1.8 uA | 2.1 uA | +17 % | external flash deep power-down added in fw 1.3 |
| Measurement (per event) | 24 uC | 22 uC | -8 % | |
| Radio uplink (per event) | 48 mC | 55 mC | +15 % | 1.1 tries on average |
| Average current | 15.2 uA | 17.4 uA | +14 % | |

## Life estimate
Battery, usable fraction, self-discharge, temperature derating, margin: result in years.
Assumptions listed.

## Validation results
Hot, cold, end of life, low battery, brown-out, alarm latency, soak: pass / fail with evidence.

## Rules for future changes
- Any new periodic task or radio message adds its line to docs/power/profile.txt and the
  battery_life.py result is updated in this report.
- Measure the sleep floor after every hardware change.
```
