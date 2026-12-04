# Python on embedded devices

Use this for **MicroPython** (ESP32, ESP8266, Raspberry Pi Pico / RP2040, STM32 pyboard),
**CircuitPython** (Adafruit and many RP2040 / ESP32-S boards) and **Python on embedded Linux**
(Raspberry Pi, BeagleBone, industrial gateways). All the ideas in SKILL.md still apply:
draw first, settings and pins in one place, one file per real thing, names with units, plain
comments, visible errors, safe by default. This file shows how to do them in Python.

Contents
1. Project layout
2. settings.py with safe ranges
3. pins.py
4. Names, comments and style
5. main.py that reads like a story
6. Non-blocking timing (wrap-safe)
7. State machine with its drawing
8. Interrupts in MicroPython
9. asyncio for several jobs at once
10. Errors, logging and safe state
11. Reliability: watchdog, reset reason, safe boot, flash wear
12. Memory on small boards
13. Secrets
14. Deploying to the board
15. Testing on a PC
16. CircuitPython differences
17. Python on embedded Linux (Raspberry Pi, gateways)
18. Common Python-on-device problems
19. Checklist

---

## 1. Project layout

```
project/
├── README.md  PROJECT_MAP.md  HOW_TO_CHANGE.md  CHANGELOG.md
├── docs/                pin_map.md, states.md, error_codes.md, troubleshooting.md
├── device/              Everything copied to the board
│   ├── boot.py          Runs first: safe-boot check only (keep tiny)
│   ├── main.py          Short story: set up, then loop of named steps   (code.py on CircuitPython)
│   ├── settings.py      ALL changeable values: unit, safe range, default
│   ├── pins.py          ALL pin numbers
│   ├── version.py       FIRMWARE_VERSION = "1.3.0"
│   ├── secrets_example.py   Fake WiFi / keys (real secrets.py is not committed)
│   └── lib/             One module per real thing: pump.py, pressure_sensor.py, leds.py, log.py
├── tests/               PC tests with fake hardware
├── tools/               deploy script, requirements for PC tools
└── .gitignore
```

Why the `device/` folder: everything inside it goes to the board, everything outside stays on
the PC. Nobody copies tests or docs onto a board with 1 MB of flash by mistake.

## 2. settings.py with safe ranges

```python
# =============================================================================
# FILE:  settings.py
# WHAT:  Every value a person may want to change, in one place.
# HOW:   Change the number, keep it inside the "Safe range", copy the file to the
#        board and restart. A value outside the range stops at start-up with a
#        clear message, so a typing mistake cannot run on the device.
# =============================================================================

# ===== SECTION: Pressure =====

# CHANGE HERE: pressure below which the main pump should start.
# Unit: bar. Safe range: 2.0 - 12.0. ASSUMPTION: 5.5 bar, confirm on site.
PUMP_START_PRESSURE_BAR = 5.5

# CHANGE HERE: pressure that counts as "back to normal". Must be above the start level.
# Unit: bar. Safe range: 2.5 - 14.0.
PRESSURE_NORMAL_BAR = 6.5

# ===== SECTION: Timing =====

# CHANGE HERE: how long the main pump may take to show "running".
# Unit: milliseconds. Safe range: 5000 - 60000. Default 15000 (15 s).
PUMP_START_TIMEOUT_MS = 15000


# ===== SECTION: Start-up check (do not change) =====
def _check(name, value, low, high):
    if not (low <= value <= high):
        raise ValueError("settings.py: %s = %s is outside the safe range %s .. %s"
                         % (name, value, low, high))

def check_all():
    """Stop at start-up if any setting is outside its safe range."""
    _check("PUMP_START_PRESSURE_BAR", PUMP_START_PRESSURE_BAR, 2.0, 12.0)
    _check("PRESSURE_NORMAL_BAR", PRESSURE_NORMAL_BAR, 2.5, 14.0)
    _check("PUMP_START_TIMEOUT_MS", PUMP_START_TIMEOUT_MS, 5000, 60000)
    if PRESSURE_NORMAL_BAR <= PUMP_START_PRESSURE_BAR:
        raise ValueError("settings.py: PRESSURE_NORMAL_BAR must be above PUMP_START_PRESSURE_BAR")
```

Python has no compile step on the board, so `check_all()` is called first thing in `main.py`.
On a failure, the device shows the settings error (LED pattern / log) and stays in a safe state.

## 3. pins.py

```python
# =============================================================================
# FILE:  pins.py
# WHAT:  Every pin, in one place. If a wire moves, change it only here.
# HARDWARE: Matches docs/pin_map.md. Update both together.
#
#  GPIO | Connected to                 | Dir | Active | Note
#  -----+------------------------------+-----+--------+--------------------------
#  34   | Pressure sensor 4-20 mA      | AI  |   -    | 150 ohm to GND (ESP32 ADC1)
#  27   | Fire panel FIRE contact      | DI  |  LOW   | dry contact, internal pull-up
#  25   | Pump running contact         | DI  |  LOW   | dry contact, internal pull-up
#  26   | Alarm buzzer relay           | DO  |  HIGH  | via transistor driver
#  2    | Status LED                   | DO  |  HIGH  | on-board LED
# =============================================================================
PRESSURE_SENSOR_ADC = 34   # HARDWARE: ADC1 pin. ESP32 ADC2 pins fail while WiFi is on.
FIRE_ALARM_INPUT = 27      # HARDWARE: LOW = fire
PUMP_RUNNING_INPUT = 25    # HARDWARE: LOW = running
ALARM_RELAY_OUTPUT = 26    # HARDWARE: HIGH = buzzer on
STATUS_LED = 2
```

## 4. Names, comments and style

- Follow PEP 8: `snake_case` for functions and variables, `CAPS` for settings and constants,
  `CamelCase` for classes. Four spaces, no tabs.
- Names with units: `pressure_bar`, `timeout_ms`, `battery_voltage_mv`, `is_pump_running`.
- Every module starts with the header block (WHAT / HARDWARE / CHANGE / SAFETY) and every function
  has a one-to-three-line docstring in plain words, with units.
- Same searchable markers as C: `CHANGE HERE:`, `DANGER:`, `HARDWARE:`, `ASSUMPTION:`, `TODO:`, `WHY:`.
- Type hints help readers and editors on PC and Linux code (`def read_bar(self) -> float:`).
  On MicroPython they are allowed but cost a little flash; use them in shared libraries, skip them
  in tiny scripts.
- No clever one-liners, no deep nesting, functions short. Python makes it easy to write a 200-line
  `while True` loop; split it into named steps instead.
- Avoid `from module import *`: the reader cannot see where a name comes from.

## 5. main.py that reads like a story

```python
# main.py - start-up, then the main loop. Each line is one named step.
import time
import settings, pins, version
import log, inputs, pressure_sensor, pump_watch, leds, errors, health   # from /lib (on the import path)

settings.check_all()                    # stop here if a setting is outside its safe range
health.start()                          # watchdog + log reset reason
log.info("MAIN", "Started. Firmware %s" % version.FIRMWARE_VERSION)

inputs.init()
pressure_sensor.init()
pump_watch.init()
leds.init()

while True:
    now_ms = time.ticks_ms()
    inputs.update(now_ms)               # 1. read switches (debounced)
    pressure_sensor.update(now_ms)      # 2. read pressure every PRESSURE_READ_INTERVAL_MS
    pump_watch.update(now_ms)           # 3. decide: is the pump doing its job?
    leds.update(now_ms)                 # 4. show status to people
    health.feed()                       # WHY: if a step above hangs, the watchdog resets the board
    time.sleep_ms(10)                   # let the CPU rest; loop runs about 100 times a second
```

## 6. Non-blocking timing (wrap-safe)

MicroPython's millisecond counter wraps around. Always use the `ticks_` helpers:

```python
import time

started_ms = time.ticks_ms()
...
# WHY: ticks_diff handles the counter wrapping back to zero; "now - start" does not.
if time.ticks_diff(time.ticks_ms(), started_ms) >= settings.PUMP_START_TIMEOUT_MS:
    ...
next_run_ms = time.ticks_add(next_run_ms, PERIOD_MS)   # drift-free periodic work
```

Never `time.sleep()` for seconds inside the main loop; a long sleep freezes every other job
and the watchdog. On embedded Linux, use `time.monotonic()` (never wall-clock `time.time()`
for timeouts, because the clock can jump when NTP corrects it).

## 7. State machine with its drawing

```python
# PUMP WATCH STATE MACHINE  (same drawing in docs/states.md)
#
#   +--------+  pressure < PUMP_START_PRESSURE_BAR   +-----------------+
#   | NORMAL | ------------------------------------> | WAITING_FOR_PUMP|
#   +--------+                                       +-----------------+
#      ^   ^       pump running signal ON                 |        |
#      |   +----------------------------------------------+        | no running signal in
#      |        (via RUNNING, see below)                           | PUMP_START_TIMEOUT_MS
#      | technician reset                                          v
#      +--------------------------------------------------- +--------+
#                                                           | FAILED |
#                                                           +--------+

NORMAL = "NORMAL"                     # WHY: strings make the log readable ("NORMAL -> FAILED")
WAITING_FOR_PUMP = "WAITING_FOR_PUMP"
RUNNING = "RUNNING"
FAILED = "FAILED"

_state = NORMAL
_state_started_ms = 0

def _change_state(new_state, now_ms):
    global _state, _state_started_ms
    log.info("PUMP", "%s -> %s" % (_state, new_state))
    _state = new_state
    _state_started_ms = now_ms

def update(now_ms):
    """Call every loop. Never waits."""
    if _state == NORMAL:
        if inputs.is_pump_running():
            _change_state(RUNNING, now_ms)
        elif pressure_sensor.is_valid() and pressure_sensor.bar() < settings.PUMP_START_PRESSURE_BAR:
            _change_state(WAITING_FOR_PUMP, now_ms)

    elif _state == WAITING_FOR_PUMP:
        if inputs.is_pump_running():
            waited_s = time.ticks_diff(now_ms, _state_started_ms) / 1000
            log.info("PUMP", "Main pump started after %.1f s - PASS" % waited_s)
            _change_state(RUNNING, now_ms)
        elif time.ticks_diff(now_ms, _state_started_ms) >= settings.PUMP_START_TIMEOUT_MS:
            errors.raise_error(errors.PUMP_DID_NOT_START)
            _change_state(FAILED, now_ms)

    # ... RUNNING and FAILED follow the drawing the same way
```

On MicroPython, module-level state with `global` is simplest for beginners. For several pumps,
use a small class (`class PumpWatch:`) so each pump has its own state.

## 8. Interrupts in MicroPython

A pin interrupt handler runs in the middle of other code. Keep it tiny:

```python
import micropython
micropython.alloc_emergency_exception_buf(100)   # WHY: lets an error inside an IRQ be printed

_pulse_count = 0

def _on_pulse(pin):
    """IRQ handler: count only. No printing, no lists, no floats, no string building."""
    global _pulse_count
    _pulse_count += 1          # small int: no memory allocation

flow_pin.irq(trigger=Pin.IRQ_FALLING, handler=_on_pulse)
```

Rules:
- Many ports run "hard" IRQs where the heap is locked: creating a float, list, dict, string or
  calling `print` raises `MemoryError`. Only set flags, increment small ints, or write into a
  pre-made `bytearray`.
- For real work, hand over with `micropython.schedule(function, argument)`, which runs the
  function soon afterwards in normal context, or set a flag that the main loop checks.
- Read multi-value shared data with interrupts briefly off:
  `state = machine.disable_irq(); copy = _pulse_count; machine.enable_irq(state)`.
- Debounce mechanical contacts in the main loop, not with IRQs (contact bounce fires many IRQs).

## 9. asyncio for several jobs at once

When a device does several things at different speeds (read sensors, talk to the cloud,
blink LEDs), `asyncio` keeps each job in its own readable function:

```python
import asyncio

async def sensor_job():
    while True:
        pressure_sensor.update(time.ticks_ms())
        await asyncio.sleep_ms(200)          # WHY: lets other jobs run while waiting

async def cloud_job():
    while True:
        await cloud.send_status()            # network waits do not freeze sensors
        await asyncio.sleep(60)

async def main():
    asyncio.create_task(sensor_job())
    asyncio.create_task(cloud_job())
    while True:
        health.feed()
        await asyncio.sleep_ms(500)

asyncio.run(main())
```

Same RTOS ideas apply: one job per task, never block (no `time.sleep` inside an `async def`),
every network wait has a timeout (`asyncio.wait_for(..., timeout)`), one owner per peripheral.

## 10. Errors, logging and safe state

```python
# lib/errors.py - every error the device can report. Never renumber old codes.
PRESSURE_SENSOR_WIRE_BROKEN = 1
PUMP_DID_NOT_START = 2
SETTINGS_INVALID = 9
```

- Every error code has a row in `docs/error_codes.md` (code, meaning, what to check, LED blinks).
- Log lines with a module tag: `log.info("PUMP", "Main pump started after 8.2 s - PASS")`.
- Wrap the top of `main.py` so an unexpected exception is logged, outputs go safe, and the board
  restarts instead of sitting dead at a `>>>` prompt:

```python
try:
    run()                                   # the main loop
except Exception as error:
    outputs.all_safe()                      # DANGER: relays off / valves closed first
    log.error("MAIN", "Crashed: %r" % error)
    log.save_last_error(error)              # keep it for the next boot
    time.sleep(5)
    machine.reset()
```

Catch specific exceptions where you can handle them (`OSError` from a sensor), and never use a
bare `except:` that hides the error without logging it.

## 11. Reliability

- **Watchdog:** `wdt = machine.WDT(timeout=8000)` and `wdt.feed()` from one place in the main
  loop, only when the loop is healthy. Note: once started it cannot be stopped, so start it after
  settings are checked.
- **Reset reason:** log `machine.reset_cause()` (power-on, watchdog, hard reset, deep sleep) and
  the firmware version at every boot; count watchdog resets.
- **Safe boot:** in `boot.py`, if a "safe" button is held at power-up, skip `main.py` so a crashing
  program can still be fixed over USB.
- **Flash wear:** the board's file system lives in flash. Do not write log files or settings on
  every loop; buffer and write rarely, rotate log files with a size limit.
- **Settings saved by the device** (calibration): write to a new file, then rename over the old one,
  so a power cut during the write leaves the old file intact. Store a version and checksum.
- **Brown-out:** WiFi start-up current peaks cause resets on weak supplies; check the reset cause
  and the supply when "random resets" appear.

## 12. Memory on small boards

- Import only what is needed; large libraries use precious RAM.
- `from micropython import const` and `X = const(10)` for integer constants used in hot code.
- Pre-allocate buffers (`bytearray(64)`) and reuse them; avoid building strings in loops.
- Call `gc.collect()` after start-up and occasionally in the loop; log `gc.mem_free()` in the
  status message to spot leaks.
- Compile large modules to `.mpy` with `mpy-cross` (saves RAM and start-up time), or freeze
  them into the firmware for products.

## 13. Secrets

```python
# secrets_example.py  (committed - fake values)
# HOW: copy to secrets.py on the board and fill in real values. secrets.py is in .gitignore.
WIFI_SSID = "your-wifi-name"
WIFI_PASSWORD = "your-wifi-password"
MQTT_SERVER = "example.com"
```

```python
try:
    import secrets
except ImportError:
    raise ImportError("secrets.py missing: copy secrets_example.py to secrets.py and fill it in")
```

CircuitPython uses `settings.toml` read with `os.getenv("WIFI_SSID")`; keep that file out of git too.

## 14. Deploying to the board

Write the steps in `README.md` so anyone can repeat them:

```
pip install mpremote                         # once, on the PC
cd device
mpremote connect auto cp -r . :              # copy everything in device/ to the board
mpremote connect auto reset                  # restart
mpremote connect auto repl                   # see the log; Ctrl-] to exit
```

Give the exact MicroPython firmware version the code was tested with (for example
"MicroPython v1.24 for ESP32"), because APIs change between versions.

## 15. Testing on a PC

Keep logic (state machines, conversions, checks) free of direct `machine` calls so it runs on a
PC with `pytest`, using small fake classes:

```python
# tests/conftest.py - lets PC tests import the board modules
import sys
sys.path.insert(0, "device")
sys.path.insert(0, "device/lib")

# tests/test_pressure.py
import conversions

def test_4ma_is_zero_bar():
    assert conversions.current_to_bar(4.0, max_bar=16.0) == 0.0

def test_broken_wire_is_detected():
    assert conversions.is_wire_broken(current_ma=2.0)
```

Hardware access goes through one small module per device (`lib/hw.py`) that tests replace with a
fake. Also run the fault tests from `debugging.md` on the real board.

## 16. CircuitPython differences

- Entry file is `code.py` (not `main.py`); pins come from `board` (`board.GP15`), I/O from
  `digitalio`, `analogio`, `busio`.
- Usually no pin interrupts: use `keypad` (debounced buttons) or `countio` (pulse counting).
- The board appears as a USB drive; saving a file restarts the code. Use `settings.toml` for
  configuration and secrets.
- `time.monotonic()` loses precision after long uptimes on boards without a long-int clock; use
  `supervisor.ticks_ms()` with wrap-safe math for long-running timers.

## 17. Python on embedded Linux (Raspberry Pi, gateways)

- Run as a **systemd service** with `Restart=always`, so it starts at boot and restarts after a
  crash; logs go to the journal (`journalctl -u pump-monitor`).
- Use the `logging` module with module names, not `print`.
- Use `gpiozero` (simple) or `lgpio` for GPIO; `pyserial` for RS-485 / Modbus (`pymodbus`, `minimalmodbus`).
- Pin library versions in `requirements.txt`, install in a virtual environment (`.venv`), and
  write the install steps in the README.
- Settings in a config file (`config.toml` / `.ini`) validated at start-up with the same safe-range
  checks; secrets in environment variables or a protected file, not in code.
- Handle `SIGTERM` so a stop or shutdown puts outputs in the safe state.
- Protect the SD card: few writes, log rotation, consider a read-only root file system for products.
- For a hardware watchdog, use systemd's `WatchdogSec=` with `sd_notify`, or the Pi's watchdog device.

## 18. Common Python-on-device problems

| Symptom | Likely cause | Fix |
|---|---|---|
| `MemoryError` at random | Heap fragmentation, big strings or lists, many imports | Pre-allocate, `gc.collect()`, `.mpy` files, fewer imports |
| `MemoryError` inside an IRQ | Allocation in a hard interrupt | Only flags/counters in the IRQ; `micropython.schedule` |
| Board stuck at `>>>` after an error | Unhandled exception stopped `main.py` | Top-level `try/except` that logs and resets; watchdog |
| ADC reads wrong on ESP32 with WiFi on | ADC2 pin used | Use an ADC1 pin |
| Timer breaks after days | `now - start` instead of `ticks_diff` | Use `time.ticks_diff` |
| Works over USB, fails on its own power | Weak supply, WiFi current peaks, brown-out | Bigger supply / capacitor; log reset cause |
| File system corrupted | Writes during power loss, too many writes | Fewer writes, write-then-rename, safe shutdown |
| Code works on one board, not another | Different MicroPython version or port | Note the tested version; check port-specific APIs |

## 19. Checklist (Python)

- [ ] `settings.check_all()` runs first; every setting has `CHANGE HERE:`, unit and safe range.
- [ ] All pins in `pins.py`, matching `docs/pin_map.md`.
- [ ] `main.py` / `code.py` reads like a story; one module per real thing.
- [ ] Timers use `ticks_diff` / `ticks_add` (or `time.monotonic()` on Linux); no long sleeps in the loop.
- [ ] IRQ handlers only set flags or counters; real work deferred.
- [ ] Top-level exception handler: log, outputs safe, reset. No bare `except:` that hides errors.
- [ ] Watchdog on; reset cause and version logged at boot; safe-boot option in `boot.py`.
- [ ] Few flash writes; settings saved write-then-rename with a checksum.
- [ ] `secrets.py` / `settings.toml` not committed; example file committed.
- [ ] Deploy steps and tested MicroPython / CircuitPython / Python version written in the README.
- [ ] Logic tested on a PC with `pytest`; fault tests done on the board.
