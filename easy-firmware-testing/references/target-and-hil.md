# Tests on the board, hardware-in-the-loop, faults and production

Host tests prove the logic. These tests prove the real device: drivers, timing, interrupts,
peripherals, power, and the whole product against simulated field signals.

Contents
1. What must be tested on the board
2. Running Unity on the microcontroller
3. Test commands over UART
4. Hardware-in-the-loop (HIL) rig
5. Python test runner (pytest + pyserial) template
6. Measuring timing
7. Fault injection list
8. Power tests
9. Watchdog, reset and recovery tests
10. Communication and OTA tests
11. Soak (long-run) test
12. Production (factory) test
13. Manual test checklist for technicians

---

## 1. What must be tested on the board

| Area | Why it needs the real board |
|---|---|
| Drivers and peripherals (ADC, UART, SPI, I2C, timers, PWM) | Register settings, clock setup, pin mapping |
| Interrupt timing and priorities | Real latencies, nesting, race conditions |
| Inputs and outputs through the real circuit | Opto-isolators, filters, relay drivers, thresholds |
| Analog accuracy | Reference, divider tolerance, noise, calibration |
| Power behaviour | Start-up, brown-out, current draw, low-power modes |
| Flash / EEPROM | Write timing, wear, power cut during write |
| Communication | Real baud rates, long cables, modems, networks |
| Whole-system behaviour | Requirements end to end |

## 2. Running Unity on the microcontroller

Unity runs on the MCU unchanged. Send its output to a UART:

```c
/* unity_config.h (define UNITY_INCLUDE_CONFIG_H when compiling unity.c) */
#define UNITY_OUTPUT_CHAR(c)   board_uart_putc(c)
#define UNITY_OUTPUT_FLUSH()   board_uart_flush()
```

Build a separate **test firmware** (`main_tests.c` calling `UNITY_BEGIN()`, `RUN_TEST(...)`,
`UNITY_END()`), flash it, capture the UART to a file, then:

```
python scripts/unity_report.py serial_log.txt --junit build/target-tests.xml
```

The script also reports when the summary line is missing (the board reset or hung mid-test).

## 3. Test commands over UART

The normal firmware can offer a small, plain-text command interface for tests and service:

```
> GET IN FIRE          < OK 1
> GET AI PRESSURE      < OK 4.82
> SET OUT PUMP 1       < OK
> GET STATE            < OK RUNNING
> GET VERSION          < OK 1.4.2 2026-12-04 a1b2c3d
> BAD COMMAND          < ERR UNKNOWN
```

Rules:
- One command per line, one reply per command, always starting with `OK` or `ERR`.
- Read commands are always allowed. Commands that **drive outputs or change settings** are only
  accepted in test mode (a jumper, a test build, or a service password), because a wrong command
  on site can start a pump. `DANGER:` note in the code next to them.
- Document the commands in `docs/test_commands.md`.

## 4. Hardware-in-the-loop (HIL) rig

```
  PC (pytest)                         Rig                                   Device under test (DUT)
  +--------+   USB-UART   +-------------------------------+               +------------------+
  |        |--------------|---------------------------------------------->| UART (test cmds) |
  |        |   USB-RELAY  | relay board: dry contacts ----|-------------->| field inputs     |
  |        |--------------| DAC / 4-20 mA source ---------|-------------->| analog inputs    |
  |        |   USB-DAQ    | inputs: read relay contacts <-|---------------| relay outputs    |
  |        |--------------| USB-RS485 adapter <-----------|-------------->| RS-485 / Modbus  |
  |        |   USB / LAN  | programmable power supply ----|-------------->| power input      |
  +--------+              +-------------------------------+               +------------------+
```

- Start small: a USB-UART and a USB relay board already automate most input tests.
- A programmable power supply (with remote control) enables brown-out and power-cycle tests.
- 4-20 mA source: a calibrator with remote control, or a DAC + V-to-I circuit, or a set of
  precision resistors switched by relays (simple and stable).
- Label every rig wire with the DUT terminal it connects to; keep a rig wiring diagram in git.
- Every test starts by putting the rig in a known state (all inputs off, nominal supply).

## 5. Python test runner (pytest + pyserial) template

```
hil/
├── conftest.py        connection to the device and the rig
├── rig.py             relay board / power supply control (CHANGE HERE for your hardware)
├── test_inputs.py
├── test_pump.py
└── requirements.txt   pytest, pyserial
```

```python
# hil/conftest.py
import os
import time

import pytest
import serial   # pip install pyserial

from rig import Rig

DUT_PORT = os.environ.get("DUT_PORT", "COM5")      # CHANGE HERE or set DUT_PORT
DUT_BAUD = 115200


class Device:
    """Talks to the device's test command interface."""

    def __init__(self, port, baud):
        self.ser = serial.Serial(port, baud, timeout=0.2)

    def cmd(self, text, timeout_s=2.0):
        self.ser.reset_input_buffer()
        self.ser.write((text + "\n").encode())
        end = time.monotonic() + timeout_s
        while time.monotonic() < end:
            line = self.ser.readline().decode(errors="replace").strip()
            if line.startswith(("OK", "ERR")):
                return line
        raise TimeoutError(f"no reply to {text!r} within {timeout_s} s")

    def wait_for(self, text, expected, timeout_s):
        """Repeat a GET command until the reply matches, or fail after timeout_s."""
        end = time.monotonic() + timeout_s
        reply = ""
        while time.monotonic() < end:
            reply = self.cmd(text)
            if reply == expected:
                return time.monotonic()
            time.sleep(0.05)
        raise AssertionError(f"{text!r}: expected {expected!r}, last reply {reply!r}")

    def close(self):
        self.ser.close()


@pytest.fixture(scope="session")
def dut():
    device = Device(DUT_PORT, DUT_BAUD)
    yield device
    device.close()


@pytest.fixture()
def rig():
    r = Rig()
    r.all_inputs_off()          # known state before every test
    r.supply_volts(24.0)
    yield r
    r.all_inputs_off()          # leave the rig safe after every test
```

```python
# hil/test_pump.py
import time


def test_fire_input_starts_pump_within_2s(dut, rig):   # Verifies: REQ-004
    rig.set_input("FIRE", True)
    t0 = time.monotonic()
    t_on = dut.wait_for("GET OUT PUMP", "OK 1", timeout_s=3.0)
    assert t_on - t0 <= 2.0 + 0.2, "pump started too late (0.2 s allowed for the test link)"


def test_short_fire_pulse_is_ignored(dut, rig):         # Verifies: REQ-004
    rig.pulse_input("FIRE", seconds=0.3)
    time.sleep(1.0)
    assert dut.cmd("GET OUT PUMP") == "OK 0"
```

```python
# hil/rig.py - the only file that knows the rig hardware. CHANGE HERE for your relay board / supply.
import time

INPUT_RELAY = {"FIRE": 1, "PUMP_FEEDBACK": 2, "LOW_LEVEL": 3}   # DUT input name -> relay channel


class Rig:
    def set_input(self, name, on):
        channel = INPUT_RELAY[name]
        raise NotImplementedError(f"switch relay {channel} {'on' if on else 'off'} on your relay board")

    def pulse_input(self, name, seconds):
        self.set_input(name, True)
        time.sleep(seconds)
        self.set_input(name, False)

    def all_inputs_off(self):
        for name in INPUT_RELAY:
            self.set_input(name, False)

    def supply_volts(self, volts):
        raise NotImplementedError("set the programmable supply, or remove if the supply is fixed")
```

Run: `pytest hil -v --junitxml=build/hil.xml`. Keep the **rig** code (relay board, power supply)
in `rig.py` so that changing rig hardware never changes the tests.

## 6. Measuring timing

- Toggle a spare GPIO at the start and end of the code to measure; watch it with an
  oscilloscope or a logic analyser. This shows real execution time, jitter and interrupt load.
- Cycle counter (Cortex-M `DWT->CYCCNT`) for code timing without a scope; print min / max /
  average over many runs, not one sample.
- For end-to-end timing (input to output), the HIL rig measures from switching the input to
  seeing the relay contact close; allow for the rig's own delay and state it in the test.

## 7. Fault injection list

Each line: inject the fault, check the device reports it and goes to the safe state, remove the
fault, check it recovers (automatically or by the documented action).

| Area | Fault to inject | Expected |
|---|---|---|
| Analog sensor | Wire cut (0 mA), short (> 21 mA), value stuck | Sensor fault alarm, safe action, no wrong reading used |
| Digital input | Wire cut, chattering contact | Debounced, wire-break detected if the circuit supports it |
| Outputs | Relay coil open, contact welded (read-back mismatch) | Output fault reported |
| Communication | Cable removed, wrong baud, noise, wrong CRC, slave not answering | Timeout, retries, alarm, recovery when restored |
| Network / cloud | Network down 1 h, 1 day; server returns errors; DNS fails | Data buffered, no reset loop, reconnects, buffered data sent |
| Storage | Corrupted settings (bad CRC), flash full, write failure | Defaults or backup copy used, fault reported |
| Power | See section 8 | |
| Firmware | Stuck task (test build), stack overflow (test build) | Watchdog reset, reset reason logged |
| Time | RTC lost, time jumps, 49.7-day tick wrap (host test) | Correct behaviour, no stuck timers |
| Configuration | Out-of-range setting received | Rejected with an error, old value kept |

## 8. Power tests

| Test | How | Expected |
|---|---|---|
| Supply range | Run at minimum and maximum voltage (e.g. 18 V and 30 V on a 24 V system) | Full function |
| Slow ramp up / down | Programmable supply ramps over seconds | Clean start; brown-out reset, no half-working state |
| Dips and short interruptions | Drop to 0 V / 50 % for 10 ms, 100 ms, 1 s | Either rides through or resets cleanly |
| Power cycling | 1000 on/off cycles with random off times | Starts every time; settings intact |
| Power cut during flash write | Cut power at random moments during a settings save (repeat 100+ times) | Old or new settings, never corrupt |
| Current draw | Measure in each mode (normal, sleep, transmit, all relays on) | Within the power budget |

## 9. Watchdog, reset and recovery tests

- Hang a task on purpose in a test build: the watchdog resets the device and the reset reason
  (`WATCHDOG`) is logged and readable (`GET RESET_REASON`).
- Outputs during and after reset are in the safe state.
- A boot loop (repeated resets) is detected and leads to a safe mode, not endless restarts.
- After any reset, the device returns to the correct state (pump running again if the fire input
  is still active).

## 10. Communication and OTA tests

- Protocol conformance: every function code / message type, all error responses, maximum frame
  size, broadcast, timing between frames (for Modbus RTU: 3.5 character silence).
- Load: maximum message rate for an hour; check no memory or buffer growth.
- OTA update: normal update; power cut during download and during install; corrupted image;
  wrong-signature image; image for another board; downgrade; rollback when the new firmware
  fails to start. The device must always end up running a valid firmware.

## 11. Soak (long-run) test

- Run the full device on the rig for **at least 72 hours** (one to two weeks before a major
  release), with inputs changing on a schedule and communication active.
- Log every hour: uptime, free memory / largest free block, stack high-water marks, error
  counters, reset count, queue maxima.
- Pass: no reset, no growth in memory use or error counters beyond the expected, all requirements
  still met at the end.
- Long timers (days, 49.7-day wrap) are tested on the host by fake time, not by waiting.

## 12. Production (factory) test

Short (under a minute or two), automatic, run on every board:

```
1. Power rails in range (measured by the fixture)                    -> record values
2. Program firmware; read back version and CRC                       -> record
3. Self-test command: RAM, flash CRC, clock, peripherals             -> PASS / FAIL code
4. Each input: fixture switches it, device reports it                -> PASS / FAIL per input
5. Each output: device switches it, fixture reads it                 -> PASS / FAIL per output
6. Analog: apply 4 / 12 / 20 mA, check and store calibration         -> values within limits
7. Communication: RS-485 loopback, modem answers AT, network attach  -> PASS / FAIL
8. Write serial number, hardware revision, test date                 -> record
9. Print label only if every step passed
```

- Results saved per serial number (CSV or database) with firmware and fixture versions.
- Production test firmware or commands must not ship enabled in the final firmware unless locked.
- Fixture self-check (golden board) at the start of each shift.

## 13. Manual test checklist for technicians

For tests that cannot be automated (front panel, display, buzzer, field commissioning):

```
Test ID   Step                                      Expected                    Result  Initials
MT-01     Press TEST button 2 s                     All LEDs on, buzzer beeps   [ ]
MT-02     Disconnect pressure sensor at TB3 4-5     "SENSOR FAULT" LED within 5 s [ ]
MT-03     Reconnect sensor                          Fault clears by itself      [ ]
```

Write each step as one action and one observable result; a technician should never need to
interpret firmware behaviour.
