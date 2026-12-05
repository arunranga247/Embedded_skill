---
name: easy-low-power-design
description: Design battery-powered and energy-saving embedded products the way experienced low-power engineers do - an energy budget before choosing parts, a power tree with low quiescent-current regulators and switched loads, firmware that sleeps in the deepest mode and wakes on events, radio duty-cycling (BLE intervals, LTE-M / NB-IoT PSM and eDRX, LoRaWAN class A, Wi-Fi DTIM), current measurement with a power analyzer, and battery-life validation - following the standards that apply - EU ecodesign standby limits (Regulation (EU) 2023/826, IEC 62301 measurement), battery standards (IEC 60086, IEC 62133-2 / IS 16046, IEC 61960, UN 38.3, EU Battery Regulation 2023/1542), EEMBC ULPMark, and the radio duty-cycle rules (ETSI EN 300 220). Includes scripts that calculate battery life from a duty-cycle profile and analyse current-measurement logs. Use this skill whenever the user mentions battery life, low power, sleep / deep sleep / stop / standby mode, coin cell, CR2032, AA, Li-SOCl2, LiPo, microamps, current consumption, quiescent current, standby power, power budget, energy harvesting, solar or supercap power, wake-up sources, PSM, eDRX, advertising interval, "the battery dies too fast", "how long will the battery last" or "the sleep current is too high", even if they do not say "low power design".
---

# Easy Low Power Design

A battery product lives or dies on one number: the **average current**. Most of it is usually
lost in places nobody looked at: a 10 k pull-up held low, a regulator that eats 50 uA doing
nothing, a sensor that was never told to sleep, a debugger left connected while measuring.
This skill makes the energy **planned on paper first, measured on the bench second, and
explained so anyone can keep it low** when the code changes later.

Goals, in order:

1. **Safe first.** Saving energy never delays an alarm or safety function, the device warns
   well before the battery is empty, brown-out never corrupts memory or leaves outputs on, and
   lithium cells are used within their safety rules.
2. **Measured, not guessed.** Every figure in the budget is checked with a real measurement
   of a real board, without the debugger.
3. **Biggest first.** Fix the item that takes the most charge; ignore the rest until it matters.
4. **Simple.** One power-settings file, one drawing of the power states, one energy budget
   table that any engineer or technician can read and update.

Write all code, documents and commit messages as the user's own engineering work: no
assistant, AI or tool names in the deliverables.

## Which reference to read

| Task | Read |
|---|---|
| Which standards and regulations apply (standby power, batteries, transport, radio duty cycle, alarms); radio low-power settings | `references/standards.md` |
| Power tree, regulators, load switches, pull-ups, dividers, sensors, leakage, battery choice, pulse loads, buffer capacitors, energy harvesting | `references/hardware.md` |
| Sleep modes per chip, wake sources, power state machine, GPIO before sleep, tickless RTOS, radio strategies, watchdog, code examples | `references/firmware.md` |
| Measuring current, finding the sleep-current floor, culprit table, validation tests, power report | `references/measurement.md` |

Scripts (Python 3, no extra packages):

- `scripts/battery_life.py` - battery life from a duty-cycle profile: average current, share of
  each state, life in years with self-discharge and derating, allowed current for a target
  life, and a pulse check (voltage drop and buffer capacitor size).
- `scripts/current_log.py` - analyse a current log exported from a power analyzer (CSV):
  average, sleep floor, peaks, wake events and charge per event, projected battery life, and a
  ready profile for `battery_life.py`.

---

## Workflow

### Step 1: Power requirements sheet

Before parts or code, fill `docs/power/requirements.md`:

| Item | Example |
|---|---|
| Power source | 1 x ER14505 Li-SOCl2 (3.6 V, 2.6 Ah), not replaceable by user |
| Life target | 5 years at 25 C, 3 years at -20 C, with 20 % margin |
| Temperature range | -20 to +60 C (outdoor enclosure) |
| What it does and how often | Measure level every 15 min, send by LoRaWAN every hour, alarm at once |
| Latency limits (safety) | Alarm input to radio message within 2 s, whatever the sleep state |
| Low battery | Warning sent at 20 % left (at least 30 days before end); keep alarm function to the end |
| Rules that apply | EN 300 220 duty cycle, IEC 62133-2 / UN 38.3 for the cell, EU Battery Regulation labelling |

Unknown values: write `ASSUMPTION:` and ask the user (life target, temperature range and how
often it must report are the usual unknowns).

### Step 2: Energy budget before choosing parts

List every state (sleep, measure, radio, alarm) with current, duration and repeat period, plus
everything that is **always on** (regulator quiescent current, dividers, pull-ups, sensors in
standby). Run `scripts/battery_life.py`; it shows which item takes the most charge and whether
the target is reachable. Change the design where the budget says, not where it feels important.
Keep the profile file in git (`docs/power/profile.txt`) and update it when the design changes.

### Step 3: Hardware for low power

- Draw the **power tree**: battery -> protection -> regulator(s) -> loads, with the quiescent
  current of each block and which loads are switched off in sleep.
- Regulators with nano-amp quiescent current, or run the MCU directly from the battery when the
  voltage range allows. A classic LDO such as AMS1117 (about 5 mA) can empty a coin cell in days.
- Switch off what sleeps: sensors, dividers, LEDs and external flash on a load switch or GPIO
  supply; put chips that stay powered into their deep power-down mode.
- No current through resistors in sleep: no pull-up held low, no always-on divider.
- Check pulse loads against the battery's internal resistance (`battery_life.py --vmin`); add
  a low-leakage buffer capacitor when needed.
- Brown-out reset set above the lowest voltage at which flash writes and the radio still work.
Details and part examples: `references/hardware.md`.

### Step 4: Firmware that sleeps

- Draw the **power state machine** (states, wake sources, what is on in each state).
- Event-driven: sleep until an interrupt, RTC alarm or radio event; no polling loops, no busy
  waits. With an RTOS use tickless idle.
- Use the deepest mode that still keeps what is needed (RAM, RTC, wake pins) and meets the
  latency limits from step 1.
- Before sleep: peripherals off, GPIO in their lowest-leakage state, no floating inputs, no
  back-powering of switched-off chips; after wake: restore clocks.
- All intervals and power settings in one file (`power_config.h` / `power_config.py`), each
  with its unit and the reason for its value.
Patterns and code per chip family: `references/firmware.md`.

### Step 5: Radio duty cycle

Radio is usually the biggest consumer. Send less often, send less data, batch messages, keep
connection times short, and use the protocol's sleep features (BLE connection interval and
peripheral latency, LTE-M / NB-IoT PSM and eDRX, LoRaWAN class A with ADR, Wi-Fi light sleep with
DTIM). Respect the regulatory duty-cycle limit of the band. Settings and limits:
`references/standards.md` section 5.

### Step 6: Measure and find the floor

Measure with a power analyzer (no multimeter for pulses), debugger and USB disconnected, from
the battery voltage. Export the log and run `scripts/current_log.py`; compare the sleep floor
and charge per event with the budget. If the floor is higher than the sum of the datasheet
values, follow the divide-and-conquer method and culprit table in
`references/measurement.md`.

### Step 7: Validate

- Life: measured profile in `battery_life.py`, with the cold-temperature derating.
- Temperature: sleep current at the highest temperature (leakage rises fast with heat).
- End of life: run from a supply at the cut-off voltage with a series resistor that copies the
  aged battery; the radio pulse, flash write and alarm must still work.
- Low-battery warning appears at the planned level; brown-out (slow ramp down and up) leaves the
  device in a safe, working state.
- Alarm latency measured from deep sleep.
- Long soak test (days) with wake counters to find unexpected wake-ups.

### Step 8: Document

Power report `docs/power/report.md` (template in `references/measurement.md`): power tree,
state machine, budget versus measurement, life estimate with assumptions, test results, and
the rules for future changes ("any new task must add its line to the profile").

---

## When the battery dies too fast

Do not change code first. Measure: 1) sleep floor, 2) charge per wake event, 3) how often it
really wakes (counters, log). Compare each with the budget; the biggest difference is the
fault. Common causes: debugger or USB-serial chip powered, sensor not in sleep, pull-up held
low, floating input, radio retries or failed connections, a timer waking every millisecond,
battery colder than planned. Report as: Problem, Measurements, Cause, Fix, Checked.

## Explaining to a non-expert

- The battery is a bucket of water (mAh); the device drinks through a straw (mA). Life = bucket
  size / average drinking. A tiny leak that never stops (sleep current) often wastes more than
  the big gulps (radio) that happen once an hour.
- 1 mAh lasts 1000 hours at 1 uA; a CR2032 at 10 uA average lasts about 2 years.
- Show them the budget table: it says where the water goes.

## Final checklist

- [ ] Requirements sheet: source, life target with margin, temperature, latency limits, low-battery plan.
- [ ] Energy budget in git; `battery_life.py` result meets the target with margin at the coldest temperature.
- [ ] Power tree drawn with quiescent currents; switched loads; no resistor current in sleep.
- [ ] Pulse loads checked against battery resistance; buffer capacitor if needed; brown-out level set.
- [ ] Power state machine drawn; event-driven firmware; deepest suitable sleep; GPIO set before sleep.
- [ ] Power settings in one file with units and reasons.
- [ ] Radio duty cycle and band rules respected.
- [ ] Measured without debugger; floor and events match the budget within 20 %.
- [ ] Hot-temperature, end-of-life, brown-out, low-battery and alarm-latency tests passed.
- [ ] Battery standards and labelling covered; power report written; no AI names in any file.
