# Finding and solving problems

Use this when firmware or a device "does not work", behaves strangely, resets, gives wrong
values, or fails only in the field. The aim is to find the real cause with evidence, fix it
with the smallest safe change, and make sure it cannot quietly come back.

Contents
1. The 7-step method
2. Hardware or software? Quick split
3. Common embedded problems (symptom -> cause -> check -> fix)
4. Tools for finding problems (no expensive equipment needed)
5. Using git to find what broke it
6. Writing the fix
7. Reporting to the user
8. Template: docs/troubleshooting.md for technicians

---

## 1. The 7-step method

Work in this order. Skipping to "try a fix" is the most common way to waste a day.

1. **Describe the problem in one sentence:** what should happen, what happens instead, and
   when. "Pump START is not logged when pressure drops below 5.5 bar, only after a reboot."
2. **Collect evidence before changing anything:** serial log, error code, LED pattern, the
   exact firmware version (printed at boot), what changed recently (`CHANGELOG.md`, `git log`),
   and whether it happens every time or randomly.
3. **Reproduce it.** Find the shortest way to make it happen again. A problem that cannot be
   reproduced cannot be proven fixed. If it is random, note time, temperature, load, what was
   switching nearby.
4. **Split hardware vs software** (section 2). Measure before assuming.
5. **List possible causes, most likely first,** using the table in section 3. For each, write
   how to prove or disprove it.
6. **Test one cause at a time, change one thing at a time.** Two changes at once means you will
   not know which one mattered.
7. **Fix, prove, protect** (section 6): smallest fix, show it works with the same reproduction
   steps, then add a guard (check, log, assert, or test) so it cannot return silently.

If the user is not technical, ask for evidence in simple terms: "Please send a photo of the LED,
the last 20 lines of the serial log, and tell me what you did just before it happened."

## 2. Hardware or software? Quick split

| Check | How | If wrong |
|---|---|---|
| Power supply voltage | Multimeter at the MCU pins, also while relays / modem / motor switch | Brown-out resets, random behaviour |
| Ground connected between all boards | Continuity test | Garbage on UART / RS-485, wrong ADC |
| Wiring matches `docs/pin_map.md` and `pins.h` | Check each wire against the table | Input never changes, wrong output |
| Input signal really changes | Multimeter / LED on the input while operating the switch | Problem is outside the MCU |
| Old firmware version works? | Flash the previous release | If old works: software change. If old also fails: hardware or site |
| Same board on the bench works? | Swap boards / move to bench | Works on bench, fails on site: noise, power, cable length, temperature |

## 3. Common embedded problems

| Symptom | Likely causes | How to check | Usual fix |
|---|---|---|---|
| Random resets | Watchdog not fed (a blocking call); brown-out when a relay/modem switches; stack overflow | Read the reset-reason register at boot and log it; measure supply during switching | Remove blocking code; bigger supply capacitor / separate supply for relays and modem; larger stack, fewer big local arrays |
| Input flickers or triggers by itself | No pull-up/pull-down; no debounce; long cable picking up noise | Log raw input changes with timestamps | Enable pull-up; debounce in software (`INPUT_DEBOUNCE_MS`); RC filter or opto-isolator for long cables |
| Analog value wrong or jumping | Wrong reference voltage or attenuation; wrong shunt resistor; ADC pin shared with radio (ESP32 ADC2 + WiFi); noise | Log raw ADC value and millivolts; measure the pin voltage with a meter | Correct scale in `settings.h`; use ADC1 on ESP32; average several readings; check sensor supply |
| 4-20 mA reads zero | Broken wire or sensor unpowered (current < 4 mA) | Measure loop current | Treat < 3.8 mA as "wire broken" error, not zero pressure |
| UART / serial shows garbage | Wrong baud rate; 5 V vs 3.3 V levels; missing ground; wrong clock setting | Check baud on both sides; scope the TX line | Match settings; level shifter; common ground |
| Modbus / RS-485 no reply | A/B swapped; wrong address, baud or parity; missing 120-ohm terminators at the two cable ends; reply arrives before driver switches to receive | Try one device alone at short cable; swap A/B; log request and timeout | Correct settings; one 120-ohm terminator at each of the two cable ends (not at every device); fix DE/RE timing |
| I2C hangs forever | Missing pull-ups; a device holding SDA low after a reset; no timeout | Measure SDA/SCL idle (should be high) | Add pull-ups; bus-recovery clocks at startup; timeouts on every I2C call |
| Works for days, then stops | Timer wrap-around (`millis()` after about 49 days); counter overflow; memory leak; log buffer filling | Search for `now > start + x` comparisons; check counter types | Use `(now - start) >= wait`; bigger types; no `malloc` |
| Value correct in debugger, wrong at speed | Variable shared with an interrupt not `volatile` / not protected | Find variables written in ISR and read in main | `volatile` plus disable interrupts briefly while copying multi-byte values |
| Relay chatters on and off | No hysteresis around a limit | Log value and relay state together | Separate ON and OFF levels (for example start 5.5 bar, stop 6.5 bar) |
| Works on bench, fails on site | Noise from motors, long cables, poor earth, heat, weak mobile signal | Log on site for a day; check temperature and signal strength | Shielded cable, opto-isolation, ferrites, enclosure ventilation, external antenna |
| Settings lost after power cut | Saved to RAM only; flash write interrupted | Power-cycle test | Save with checksum, two copies, verify on boot |
| Firmware too big / out of RAM | Large buffers, printf with floats, debug code left on | Read the build's memory report | Smaller buffers, disable float printf, remove unused libraries |

## 4. Tools for finding problems

- **Serial log with module tags and levels.** `[PUMP]`, `[MODEM]`; levels `ERROR`, `WARN`,
  `INFO`, `DEBUG`. A setting in `settings.h` turns `DEBUG` on and off.
- **Log the firmware version and reset reason at every boot.** Half of field problems are
  "which version is actually running?".
- **LED blink codes** for devices without a screen, documented in `docs/error_codes.md`.
- **Debug pin.** Toggle a spare pin at the start and end of a function and look at it with a
  logic analyzer or oscilloscope to measure time and catch missed deadlines.
- **Asserts** that log file and line and go to a safe state, for "this can never happen" cases.
- **Counters** for retries, timeouts and resets, shown in the status log. Rising numbers show a
  problem before it becomes a failure.

## 5. Using git to find what broke it

If an older version worked:

```
git log --oneline              # list changes; read the messages
git diff v1.2.0 v1.3.0         # see exactly what changed between two releases
git bisect start               # let git help find the first bad change:
git bisect bad                 #   current version is bad
git bisect good v1.2.0         #   this release was good
#  build + test the version git checks out, then type "git bisect good" or "git bisect bad"
#  repeat until git names the first bad commit
git bisect reset               # go back when finished
```

This is why each commit should hold one change with a clear message (see `git.md`).

## 6. Writing the fix

- Fix the **cause**, not the symptom. A longer timeout that hides a pump that starts slowly is
  not a fix if the pump is actually failing.
- Make the **smallest** change that fixes it. Do not mix a fix with a cleanup.
- Add a **guard**: a range check, an error code, a log line, or an assert, so the same fault is
  visible next time.
- Add a `WHY:` comment at the fix that names the problem it prevents.
- Update `CHANGELOG.md` (Fixed: symptom, cause, fix) and `docs/troubleshooting.md` if a
  technician could meet the same symptom.
- Prove it with the same reproduction steps from step 3. If it was random, run long enough to
  be convincing and say how long.

## 7. Reporting to the user

Use this shape, in plain words:

```
Problem:   what was going wrong (one sentence)
Cause:     why it happened (with the evidence that proves it)
Fix:       what was changed, which file, and why this fixes the cause
Checked:   how it was tested and the result
Prevent:   the guard or check added so it is caught early next time
Still open: anything not yet proven (for example "needs a 24-hour site test")
```

If the cause is not proven yet, say so clearly and give the next test to run. A guess written
as a fact sends the technician the wrong way.

## 8. Template: docs/troubleshooting.md

```markdown
# Troubleshooting

Start here: note the LED pattern and the last lines of the serial log (115200 baud).

| What you see | Most likely reason | What to check / do |
|---|---|---|
| LED off | No power | 24 V at terminal X1; fuse F1 |
| LED 1 blink, pause | Pressure sensor wire broken | Sensor cable, 24 V to sensor |
| LED 2 blinks, pause | Pump did not start in time | Pump panel in AUTO? Overload tripped? |
| Device restarts every few minutes | Power dips when relay switches | Supply voltage while relay clicks |
| "[MODEM] no network" in log | No mobile signal / SIM | Antenna connected? SIM active? |

Still not solved: send the serial log, firmware version (shown at start-up) and a photo of the
wiring to the engineer.
```
