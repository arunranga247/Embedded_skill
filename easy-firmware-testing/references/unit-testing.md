# Unit tests on the PC: design, write, run, measure

Most firmware bugs are in logic: decisions, timing, state machines, calculations, parsers. All of
that can be tested on a PC in seconds if the code is arranged for it.

Contents
1. Arrange the code so it can be tested
2. Fakes for hardware, time and storage
3. Tools
4. Writing a test: structure and naming
5. What to test in every module
6. Testing state machines
7. Testing time and timer wrap-around
8. Testing interrupt-driven code
9. Testing calculations, CRC and parsers
10. Mocks (CMock) vs fakes
11. Host build with CMake + Unity
12. Coverage
13. MicroPython and Python on devices: pytest

---

## 1. Arrange the code so it can be tested

```
 +-----------------------------+
 | app/    pump_control.c      |  logic only: decisions, states, limits   <- unit tested on PC
 +-----------------------------+
 | iface/  io.h  time.h  nv.h  |  small interface functions                <- replaced by fakes in tests
 +-----------------------------+
 | bsp/    io_stm32.c ...      |  registers, HAL calls                     <- tested on the board
 +-----------------------------+
```

- Logic files include only the interface headers, never the vendor HAL. Then they compile on a PC.
- Inputs come in as function arguments or through interface calls; outputs go out the same way.
  No hidden globals shared with interrupts.
- One function per decision, small enough to test with a handful of cases.

## 2. Fakes for hardware, time and storage

A **fake** is a simple PC version of an interface that the test controls.

```c
/* iface/io.h - what the logic needs from the hardware */
#include <stdbool.h>
bool io_fire_input_active(void);
float io_pressure_bar(void);
void io_pump_set(bool on);

/* iface/time.h */
#include <stdint.h>
uint32_t time_now_ms(void);
```

```c
/* test/fakes/fake_io.c - used only in tests */
#include "io.h"
#include "time.h"

bool  fake_fire = false;        /* the test sets these */
float fake_pressure = 5.0f;
bool  fake_pump_on = false;     /* the test reads this */
uint32_t fake_now_ms = 0;

bool io_fire_input_active(void) { return fake_fire; }
float io_pressure_bar(void) { return fake_pressure; }
void io_pump_set(bool on) { fake_pump_on = on; }
uint32_t time_now_ms(void) { return fake_now_ms; }

void fake_reset(void)
{
    fake_fire = false;
    fake_pressure = 5.0f;
    fake_pump_on = false;
    fake_now_ms = 0;
}
```

Fakes are plain code anyone can read; they are preferred over generated mocks for most firmware.

## 3. Tools

| Tool | Language | Notes |
|---|---|---|
| Unity | C | Tiny, plain C test framework; runs on PC and on the MCU |
| Ceedling | C (Ruby based) | Builds and runs Unity tests, generates CMock mocks, coverage with gcov |
| CMock | C | Generates mocks from headers (with Ceedling) |
| GoogleTest / GoogleMock | C++ | Standard for C++ projects |
| CppUTest | C / C++ | Popular in embedded, has memory-leak detection |
| pytest | Python | MicroPython / CircuitPython logic on PC, embedded Linux, HIL tests |
| gcov + gcovr / lcov | C / C++ | Coverage of host tests |

Choose one framework per language for the project and write the choice in the test plan.

## 4. Writing a test: structure and naming

Each test has three parts (Arrange, Act, Assert) and a name that is a sentence:

```c
/* test/test_pump_control.c */
#include "unity.h"
#include "pump_control.h"
#include "fake_io.h"

void setUp(void)    { fake_reset(); pump_control_init(); }
void tearDown(void) { }

/* Verifies: REQ-004 */
void test_pump_starts_when_fire_input_active_for_500ms(void)
{
    /* Arrange */
    fake_fire = true;

    /* Act: run the control loop every 10 ms for 500 ms */
    for (fake_now_ms = 0; fake_now_ms <= 500; fake_now_ms += 10) {
        pump_control_step();
    }

    /* Assert */
    TEST_ASSERT_TRUE(fake_pump_on);
}

/* Verifies: REQ-004 (boundary: shorter pulse is ignored) */
void test_pump_stays_off_when_fire_input_shorter_than_500ms(void)
{
    fake_fire = true;
    for (fake_now_ms = 0; fake_now_ms < 490; fake_now_ms += 10) {
        pump_control_step();
    }
    TEST_ASSERT_FALSE(fake_pump_on);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_pump_starts_when_fire_input_active_for_500ms);
    RUN_TEST(test_pump_stays_off_when_fire_input_shorter_than_500ms);
    return UNITY_END();
}
```

Rules:
- One behaviour per test; a failing test name tells you what broke.
- No logic in tests beyond simple loops; no copying the product's formula into the test
  (calculate expected values by hand and write the number).
- Tests are independent: `setUp()` resets everything; any order works.
- Use the product's own settings constants (`PUMP_START_DELAY_MS`) where the test is about the
  behaviour, and literal numbers where the test is about the value itself.

## 5. What to test in every module

| Case | Example |
|---|---|
| Normal operation | Pressure 5 bar -> no alarm |
| Each boundary (at, below, above) | Low limit 2.0 bar: 1.9 / 2.0 / 2.1 |
| Invalid input | Negative pressure, NaN, out-of-range setting, NULL pointer |
| Sensor / input faults | 4-20 mA at 3.5 mA (broken wire), stuck input, noisy input |
| Every state and transition | Section 6 |
| Time effects | Delays, timeouts, debounce, wrap-around (section 7) |
| Error paths | Flash write fails, buffer full, message CRC wrong |
| Start-up and reset | Default state is safe; settings loaded or defaults used |

## 6. Testing state machines

Write the transition table from the drawing, then one test per row, plus "ignored events":

| From | Event | To | Test name |
|---|---|---|---|
| IDLE | fire input 500 ms | STARTING | `test_idle_to_starting_on_fire_input` |
| STARTING | pressure OK within 10 s | RUNNING | `test_starting_to_running_when_pressure_rises` |
| STARTING | no pressure after 10 s | FAULT | `test_starting_to_fault_when_no_pressure_after_10s` |
| RUNNING | stop command | IDLE | `test_running_to_idle_on_stop` |
| FAULT | reset while fire still active | FAULT | `test_fault_stays_when_reset_with_fire_active` |
| any | unknown event | same | `test_unknown_event_ignored_in_every_state` |

Expose the current state through a getter (`pump_state_get()`) so tests can check it.

## 7. Testing time and timer wrap-around

A 32-bit millisecond counter wraps after 49.7 days. Code using `(now - start) >= delay` works
across the wrap; code using `now >= start + delay` fails. Test it on purpose:

```c
/* Verifies: REQ-020 (works after 49.7 days of uptime) */
void test_debounce_works_across_timer_wrap(void)
{
    const uint32_t start = 0xFFFFFF00u;          /* 256 ms before the counter wraps to 0 */
    fake_fire = true;
    for (uint32_t step = 0; step < 50u; step++) {    /* 0 ... 490 ms: must still be off */
        fake_now_ms = start + step * 10u;        /* wraps to 0 at step 26 */
        pump_control_step();
        TEST_ASSERT_FALSE(fake_pump_on);
    }
    fake_now_ms = start + 500u;                  /* exactly 500 ms after the input came on */
    pump_control_step();
    TEST_ASSERT_TRUE(fake_pump_on);
}
```

The test checks both sides. The classic bug (`now >= start + delay`) starts the pump **at once**,
because `start + delay` wraps to a small number; a test that only checked "on at the end" would
pass with the bug. Counting steps (not comparing time values) keeps the test loop itself safe.

## 8. Testing interrupt-driven code

Keep the interrupt handler tiny and move the work to a normal function:

```c
/* bsp: the interrupt handler only stores the byte */
void USART2_IRQHandler(void) { uart_rx_isr_byte((uint8_t)USART2->RDR); }

/* app: testable on PC */
void uart_rx_isr_byte(uint8_t b);      /* puts b in the ring buffer */
bool frame_parser_poll(frame_t *out);  /* takes bytes out, returns a complete frame */
```

The test calls `uart_rx_isr_byte()` with a byte sequence and checks `frame_parser_poll()`, including
a buffer overflow, a frame split across calls, and garbage between frames.

## 9. Testing calculations, CRC and parsers

- **Fixed-point and scaling:** test zero, full scale, negative, and the largest values (overflow).
  Compare with values calculated by hand and written in the test.
- **CRC:** use the published check value. For CRC-16/MODBUS, the check value of the ASCII string
  `"123456789"` is `0x4B37`; for CRC-32 (IEEE) it is `0xCBF43926`.
- **Parsers:** valid frames, every field at its limits, wrong length, wrong CRC, truncated frames,
  random bytes (a simple fuzz loop: 10 000 random frames must never crash or overrun).

```c
void test_crc16_modbus_check_value(void)
{
    const uint8_t data[] = "123456789";
    TEST_ASSERT_EQUAL_HEX16(0x4B37, crc16_modbus(data, 9));
}
```

## 10. Mocks (CMock) vs fakes

| | Fake (hand-written) | Mock (generated, e.g. CMock) |
|---|---|---|
| What it checks | The result / state after the code ran | The exact calls made, in order, with arguments |
| Readability | Very easy | Harder for beginners |
| Fragility | Low | Breaks when the call sequence changes |
| Use for | Most firmware logic | Drivers and protocols where the call order is the requirement |

## 11. Host build with CMake + Unity

```
project/
├── src/app/ ...            logic
├── src/iface/ ...          interface headers
├── test/
│   ├── CMakeLists.txt
│   ├── unity/              unity.c, unity.h, unity_internals.h (from the Unity repository)
│   ├── fakes/              fake_io.c, fake_io.h
│   └── test_pump_control.c
```

```cmake
# test/CMakeLists.txt
cmake_minimum_required(VERSION 3.16)
project(firmware_tests C)
enable_testing()

set(CMAKE_C_STANDARD 11)
add_compile_options(-Wall -Wextra -Werror -g -O0 --coverage -fsanitize=address,undefined)
add_link_options(--coverage -fsanitize=address,undefined)

include_directories(../src/app ../src/iface unity fakes)

function(add_unit_test name)
    add_executable(${name} ${name}.c unity/unity.c fakes/fake_io.c ${ARGN})
    add_test(NAME ${name} COMMAND ${name})
endfunction()

add_unit_test(test_pump_control ../src/app/pump_control.c)
```

Run:

```
cmake -S test -B build/test
cmake --build build/test
ctest --test-dir build/test --output-on-failure
```

The sanitizers (`address`, `undefined`) catch buffer overruns and undefined behaviour during the
PC tests (GCC / Clang on Linux or macOS; on Windows use WSL or MSYS2).

Ceedling alternative: `ceedling test:all` runs every `test/test_*.c`, and `ceedling gcov:all`
adds coverage (with the gcov plugin enabled).

## 12. Coverage

```
gcovr -r . --filter src/ --html-details -o build/coverage.html --print-summary
```

Open the HTML report and read the red lines: each one is a missing test or dead code. Targets
and coverage types: `standards.md` section 3. Report coverage per module, not only the total.

## 13. MicroPython and Python on devices: pytest

Keep device-specific modules (`machine`, `network`) out of the logic modules, then test the logic
with CPython and pytest:

```python
# lib/pump_logic.py  (runs on the device and on the PC)
class PumpLogic:
    def __init__(self, start_delay_ms):
        self.start_delay_ms = start_delay_ms
        self.fire_since = None
        self.pump_on = False

    def step(self, now_ms, fire_active, ticks_diff):
        if not fire_active:
            self.fire_since = None
            return
        if self.fire_since is None:
            self.fire_since = now_ms
        if ticks_diff(now_ms, self.fire_since) >= self.start_delay_ms:
            self.pump_on = True
```

```python
# tests/test_pump_logic.py  (PC only: pip install pytest)
from pump_logic import PumpLogic

def diff(a, b):                     # same rule as time.ticks_diff for this test
    return a - b

def test_pump_starts_after_delay():  # Verifies: REQ-004
    logic = PumpLogic(start_delay_ms=500)
    for t in range(0, 510, 10):
        logic.step(t, True, diff)
    assert logic.pump_on

def test_short_pulse_ignored():      # Verifies: REQ-004
    logic = PumpLogic(start_delay_ms=500)
    for t in range(0, 490, 10):
        logic.step(t, True, diff)
    assert not logic.pump_on
```

Passing `ticks_diff` in lets the device use `time.ticks_diff` (which handles wrap-around) and the
test use a simple version. Run with `pytest -q --junitxml=build/pytest.xml`.
