# Expert rules: what experienced embedded developers do

This file collects the practice of experienced firmware engineers: architecture, C rules,
interrupts, RTOS, timing, hardware interfacing, field reliability, communication, memory,
low power, OTA and security, testing, production and review. It makes the skill complete on its
own. Each rule has a reason, so it can be applied sensibly to cases not listed.

Read the sections the task needs (for example: writing an ISR -> section 3; FreeRTOS -> 4;
sensor wiring -> 6; anything going to the field -> 7). Keep the result easy to read: an expert
rule never needs clever code, and a beginner should still understand the outcome.

Priority when rules pull in different directions:
**Safety > Correct timing (determinism) > Easy to maintain > Short code.**

Contents
1. Architecture and layers
2. C language rules
3. Interrupts (ISR)
4. RTOS (FreeRTOS, CMSIS-RTOS2, Zephyr, RT-Thread)
5. Timing without an RTOS
6. Hardware interface (what firmware must know about the wiring)
7. Reliability in the field
8. Communication protocols
9. Memory and performance
10. Low power
11. Bootloader, OTA updates and security
12. Testing
13. Production and release
14. Extra documentation for bigger projects
15. Expert review checklist

---

## 1. Architecture and layers

**Grow the structure with the project.** A one-sensor Arduino sketch does not need five
layers; a product with several boards, an RTOS and tests does. Choose the smallest level that fits:

| Size | Layout | Use when |
|---|---|---|
| Small | `config/`, `src/<thing>.c`, `src/hal/` (the layout in SKILL.md) | One board, one person, under about 3,000 lines |
| Medium / large | `app/`, `module/`, `interface/`, `bsp/`, `platform/<mcu>/`, `middleware/`, `docs/`, `tools/`, `tests/` | Several boards or MCUs, RTOS, a team, unit tests, long product life |

Layered layout and what each folder may contain:

```
project/
├── app/          Startup order, state machines, RTOS task creation. No HAL, no registers.
├── module/       Business logic, one folder per real thing: pump/, pressure/, modem/.
│                 Uses only interface/ - never HAL, CMSIS, registers or RTOS internals.
├── interface/    Contracts only (function tables / prototypes): gpio_if.h, uart_if.h, adc_if.h.
├── bsp/          This board: maps interfaces to real pins and peripherals (led, relay, button).
├── platform/
│   └── stm32f407/   Vendor code only: CubeMX output, HAL, CMSIS, startup, linker script.
├── middleware/   Third-party: freertos/, lwip/, fatfs/ - kept apart from logic.
├── docs/  tools/  tests/
```

Dependency direction is one-way, top to bottom:

```
 app  -->  module  -->  interface  -->  bsp  -->  platform
```

- Never upward (platform must not call module), never in a circle.
- Vendor folders such as `Core/` and `Drivers/` live inside `platform/<mcu>/`, not at the root.
- Avoid "god modules" (`system_manager`, `utils`, `misc`): each module has one job.

Why: logic that does not touch hardware can be tested on a PC, moved to a new chip by rewriting
only `bsp/` and `platform/`, and read without knowing the chip.

Interface example (a contract, no implementation):

```c
/* interface/uart_if.h - any UART the modules may use. Implemented in bsp/. */
typedef struct
{
    error_t (*write)(const uint8_t *data, uint32_t length);
    error_t (*read)(uint8_t *data, uint32_t length, uint32_t timeout_ms);
} uart_if_t;
```

## 2. C language rules

Types and names
- Use `<stdint.h>` fixed-size types (`uint8_t`, `int32_t`, `uint32_t`) instead of `int`, `long`,
  `short`, `unsigned`, because their size changes between chips. `bool` from `<stdbool.h>` for
  yes/no values.
- Names: types `thing_t`, functions `module_action()`, macros and constants `MODULE_NAME_UNIT`.
- Internal functions and file variables are `static`. Other modules use getter/setter functions,
  never `extern` globals.
- `const` for anything that never changes (tables, gains, strings); it also places them in flash
  and saves RAM.
- `volatile` only for: variables shared with an ISR, DMA status, and hardware registers. Not as a
  "fix" for random bugs.

Safety habits
- Check every pointer parameter for `NULL` before use; return `ERR_INVALID_PARAM`.
- Check every return value that can fail; pass errors up or handle them.
- One project-wide `error_t` enum (`ERR_OK`, `ERR_TIMEOUT`, `ERR_BUSY`, `ERR_INVALID_PARAM`,
  `ERR_NOT_READY`, ...) instead of `return -1/-2`.
- Unsigned constants with `U` (`1000U`), macro bodies in parentheses: `#define MAX_SPEED_RPM (120U)`.
- Watch integer traps: multiply before divide only if it cannot overflow; cast to a wider type
  first (`(uint32_t)a * b`); never compare floats with `==`; avoid mixing signed and unsigned.
- Every loop has a fixed upper bound or a timeout. No recursion (stack use becomes unknown).
- No `malloc` / `free` at run time: fixed arrays with named sizes. Why: heap fragmentation and
  unpredictable timing cause failures after days in the field.
- `switch` has a `default:` that handles the impossible case safely.
- Headers: include guard or `#pragma once`; include only what the header itself needs.
- Public functions get a short doc block (`@brief`, `@param` with unit, `@return`) in plain words.
- Build with warnings on and treated seriously (`-Wall -Wextra`, and `-Werror` for releases).
  Run a static checker (cppcheck, clang-tidy, or the vendor's MISRA checker) before releases.
- In `app/` and `module/`, never call HAL directly (`HAL_GPIO_WritePin`, `HAL_UART_Transmit`);
  go through `interface/` or a named `hal/` function.

## 3. Interrupts (ISR)

**Fast in, fast out.** An ISR captures the event; a task or the main loop does the work. Target
microseconds, not milliseconds.

| Allowed in an ISR | Not allowed in an ISR |
|---|---|
| Read status register, clear the interrupt flag | Protocol parsing (Modbus, JSON, NMEA, AT commands) |
| Take a timestamp, increment a bounded counter | Control maths (PID, filters), floating-point maths |
| Copy a byte or a small fixed block into a ring buffer | `printf` / logging, display update |
| Set a flag, give a semaphore, send to a queue (`...FromISR`) | `malloc` / `free`, flash write / erase, file system |
| Start a DMA transfer, wake a task | Any wait, delay or polling loop; loops with variable length |

Typical time budget: GPIO < 5 us, UART / SPI / DMA < 10 us, I2C < 15 us, timer / CAN < 20 us.

Shared data between ISR and main code:
1. Best: a queue or ring buffer (ISR writes, task reads).
2. Double buffer: ISR fills one, task reads the other, swap when full.
3. Simple flag: `volatile bool` set in the ISR, cleared by the single reader.
4. A multi-byte value read in main code: copy it with interrupts briefly disabled, because a
   32-bit read on an 8/16-bit MCU (or a struct on any MCU) can be torn half-way by the ISR.

RTOS: inside an ISR use only `FromISR` APIs (`xQueueSendFromISR`, `vTaskNotifyGiveFromISR`,
`xSemaphoreGiveFromISR`) and finish with `portYIELD_FROM_ISR(woken)`. ISRs that call RTOS APIs
must have a priority allowed by `configMAX_SYSCALL_INTERRUPT_PRIORITY`.

Priorities follow importance: control timer > DMA > SPI / I2C > UART > buttons. A burst of
serial data must never delay the control loop.

Pattern (UART receive into a ring buffer, parse later in task / main loop):

```c
/* WHY: the ISR only stores the byte. Parsing here would block other interrupts. */
void USART1_IRQHandler(void)
{
    uint8_t received_byte = (uint8_t)(USART1->DR & 0xFFU);   /* reading DR clears RXNE */
    ring_buffer_put(&uart1_rx_ring, received_byte);           /* bounded, drops if full */
}
```

Ring buffer rules: size a power of two, one writer and one reader, count dropped bytes so an
overflow shows in the status log.

## 4. RTOS

- **One task, one job.** Classify each task:
  - Acquisition (read sensors, publish data)
  - Control (compute outputs on a fixed period)
  - Communication (protocols, buffers)
  - Service (logging, storage, health monitor)
  Never one "super task" that reads, controls, prints and writes flash in one loop.
- **Fixed-rate loops** use `vTaskDelayUntil` / `osDelayUntil`, not `vTaskDelay(1)`, which drifts
  by the work time.
- **Priorities by criticality:** control > sensors > communication > logging > idle.
- **Control timing never depends on communication.** UART data must not trigger the control loop.
- **Communication between tasks:** queues for data streams, event flags / task notifications for
  "something happened", mutexes for shared resources (flash, SD, a shared bus). Never `extern`
  globals. Never use a mutex to pass messages.
- **One owner per peripheral.** UART1 belongs to one task; others send it messages through a queue.
- **Every wait has a timeout** (no `portMAX_DELAY` on things that can fail), and the timeout is handled.
- **Priority inversion:** use mutexes (with priority inheritance), not binary semaphores, to
  protect shared resources; keep locked sections short.
- **Stack sizes:** start generous, then measure with `uxTaskGetStackHighWaterMark` and enable
  `configCHECK_FOR_STACK_OVERFLOW` and `configASSERT` during development.
- **Health monitor task:** each task reports "alive" within its period; the monitor feeds the
  hardware watchdog only when all tasks are alive, and also watches queue levels and stack margins.
- **Document every task** in `docs/task_design.md`:

```
| Task           | Type          | Period | Priority | Stack (words) | Worst-case time | Owns     |
|----------------|---------------|--------|----------|---------------|-----------------|----------|
| sensor_task    | Acquisition   | 10 ms  | 5        | 256           | 300 us          | ADC1     |
| pump_task      | Control       | 100 ms | 6        | 256           | 150 us          | Relays   |
| modem_task     | Communication | event  | 3        | 1024          | 20 ms           | UART2    |
| health_task    | Service       | 1 s    | 7        | 192           | 50 us           | Watchdog |
```

## 5. Timing without an RTOS

- **Super-loop** with non-blocking modules: each `x_update(now_ms)` returns quickly; long jobs are
  split into states.
- **Wrap-safe timers:** `(uint32_t)(now_ms - started_ms) >= wait_ms`. Never `now > start + wait`.
- **Drift-free periodic work:** `next_run_ms += PERIOD_MS;` rather than `next_run_ms = now_ms + PERIOD_MS;`.
- **Measure loop time:** keep the longest loop time and show it in the status log; if it grows,
  something is blocking.
- **Busy-waits** only for microsecond hardware timing, with a `WHY:` comment and a timeout.

## 6. Hardware interface

Firmware is only as good as its understanding of the wiring. When writing input/output code,
also tell the user about any hardware needed.

Inputs
- Every digital input has a defined level: pull-up or pull-down, never floating.
- Field contacts (panels, pumps, long cables) go through an opto-isolator or at least a series
  resistor + RC filter + protection diode/TVS; debounce in software as well (20-50 ms).
- Analog: know the ADC reference and range (ESP32 ~0-3.1 V with 11 dB attenuation; STM32 0-Vref);
  average or filter; read a channel twice after switching the multiplexer if the source is high-impedance.
- 4-20 mA: shunt resistor sized so 20 mA stays under the ADC limit; < 3.8 mA = broken wire,
  > 20.5 mA = sensor fault. Never treat a broken wire as "zero".

Outputs
- Relays and solenoids: driver transistor or ULN2003/ULN2803, flyback diode on DC coils, never a
  coil straight on an MCU pin.
- Define the safe level at power-up: pins start as inputs on most MCUs, so add pull resistors that
  hold relays OFF until firmware takes control.
- For safety-critical outputs (valves, pumps, heaters), add a hardware interlock that does not
  depend on firmware (for example a fire-alarm contact or low-pressure switch wired in series with a valve coil, so the valve closes even if the firmware hangs).

Buses
- RS-485: 120 ohm terminator at both far ends of the cable only, bias resistors once on the bus,
  common ground reference, correct DE/RE switching time.
- I2C: pull-ups present (often 4.7k), short wires; add bus recovery (clock out 9 pulses) at startup.
- UART: matching levels (3.3 V vs 5 V vs RS-232 +/-12 V) and common ground.

Power
- Brown-out detection enabled; bulk and decoupling capacitors; relays/modems on a separate or
  well-filtered supply. A 4G modem can draw ~2 A peaks.

## 7. Reliability in the field

- **Watchdog** always on in release builds; feed it from one place, only when the system is healthy.
- **Log reset reason** (power-on, watchdog, brown-out, software) and **firmware version** at boot,
  and count resets in non-volatile memory.
- **Safe state** on boot, on error and on watchdog reset.
- **Fail-safe defaults:** if settings are corrupt, load safe defaults and raise an error, never run
  on garbage.
- **Stored settings** carry a version number and CRC, with two copies (A/B), so a power cut
  during saving cannot destroy both.
- **Flash wear:** do not write flash/EEPROM on every change; write on change with a minimum
  interval, or use wear-levelling. Know the rated write cycles (often 10k-100k).
- **Retries with limits and back-off** for communication; after N failures, report and go to a
  known state instead of retrying forever.
- **Bus recovery** for stuck I2C / UART / modem; power-cycle the modem through a GPIO if it hangs.
- **Counters and health data** (errors, retries, resets, longest loop time, signal strength)
  sent in the heartbeat. Trends warn before failure.
- **Assert** in development for "cannot happen" cases; in release, log and go to safe state.
- **Time:** sync the clock (NTP / GSM / GPS) and store timestamps in UTC.

## 8. Communication protocols

- Every frame: start marker or length, payload, CRC; every request: timeout and limited retries.
- Write numbers byte by byte in a fixed byte order (`put_u16_be()`); do not send raw `struct`s
  (padding and byte order differ between compilers and chips).
- Sequence numbers or message IDs to detect lost or repeated messages.
- Modbus RTU: respect the 3.5-character silent gap, check CRC, check function code and exception
  replies, one master only.
- MQTT / cloud: TLS (MQTTS), unique credentials per device, QoS 1 for alarms, buffer events
  while offline (with a fixed-size queue and an "events dropped" counter), heartbeat at a fixed rate.
- SMS / GSM: check network registration and signal before sending; follow local sender-ID rules.
- Treat all received data as untrusted: check lengths and ranges before using them.

## 9. Memory and performance

- Static allocation only; size buffers from real needs and document why.
- Read the linker `.map` file / memory report after each build; keep 20-30% RAM and flash free
  for future changes.
- Big constant tables `const` so they stay in flash.
- Avoid float `printf` on small MCUs (adds many kilobytes); use fixed-point or integer scaling
  (`pressure_bar_x10`).
- Use DMA for continuous streams (ADC, UART at high speed); process the buffer in task context.
- Optimise only after measuring (debug pin + logic analyzer, or a cycle counter).

## 10. Low power (battery devices)

- Sleep when idle; wake on interrupt or timer; turn off peripherals, pull-ups and sensors not in use.
- Measure real current in each mode with a meter; the datasheet is the best case.
- Log battery voltage and count wake-ups; estimate battery life in the docs.

## 11. Bootloader, OTA updates and security

- OTA with two slots (A/B) and automatic rollback if the new firmware does not confirm it is
  healthy after boot.
- Firmware images are signed and the signature is checked before install; version must not go
  backwards unless allowed.
- Never keep passwords, keys or certificates in source code (see `git.md`); unique credentials per device.
- Lock the debug port (read-out protection) on production devices; keep the unlocking procedure documented.
- Do not leave debug/test commands enabled in release builds.

## 12. Testing

- **Unit tests on the PC** for logic modules (state machines, conversions, CRC, parsers) with
  Unity or CppUTest. The layered design (section 1) makes this possible: replace interfaces with fakes.
- **Boundary tests:** minimum, maximum, just outside the limits, zero, wrap-around (test the timer
  helper with values near 0xFFFFFFFF).
- **Fault tests on hardware:** unplug each sensor, short an input, cut power during a flash write,
  remove the antenna/SIM, flood the serial port, hold a button down. Each must give a clear
  error and a safe state.
- **Soak test:** run for days with logging; check memory, reset counters and timing do not drift.
- **Hardware-in-the-loop** for products: a test rig that drives inputs and checks outputs automatically.
- Write test steps in `docs/test_plan.md` so a technician can repeat them.

## 13. Production and release

- Unique device ID / serial number readable in the log and the cloud.
- Calibration values stored per device (with CRC), not hard-coded.
- Factory test mode (entered by a jumper or command) that checks every input and output quickly;
  disabled in normal operation.
- Release checklist: clean build, warnings fixed, tests passed, version raised, changelog written,
  binary and checksum archived, tag created (see `git.md`).

## 14. Extra documentation for bigger projects

In addition to the documents in SKILL.md:

| Document | When | Contents |
|---|---|---|
| `docs/architecture.md` | Layered projects | Layer drawing, what each layer may do, dependency direction |
| `docs/hardware.md` | Any peripherals | Peripheral table: peripheral, interface, connected to, settings (baud, speed) |
| `docs/modules/<name>.md` | Each module | Purpose, public functions, dependencies, data flow, state machine |
| `docs/task_design.md` | RTOS | Task table (section 4), queues / events / mutexes and who uses them |
| `docs/isr_design.md` | Interrupts | Interrupt, source, priority, max time, shared data, how work is handed to a task |
| `docs/states.md` | State machines | Drawing plus transition table: from, to, condition |
| `docs/test_plan.md` | Products | Test steps and expected results |

Transition table shape:

```
| From      | To        | When                                   |
|-----------|-----------|----------------------------------------|
| IDLE      | STARTING  | pump_request_start() called            |
| STARTING  | RUNNING   | running signal ON                      |
| STARTING  | FAULT     | no signal within PUMP_START_TIMEOUT_MS |
| FAULT     | IDLE      | technician reset                       |
```

## 15. Expert review checklist

Use when reviewing any firmware (own or someone else's). Report each finding as: where, what is
wrong, why it matters in the field, the fix.

- [ ] Layers respected: no HAL / registers in logic code; no upward or circular dependencies.
- [ ] Fixed-size types, `static` for internal items, `const` where possible, `volatile` only where needed.
- [ ] No ignored return values; pointers checked; one error enum; `default:` in every `switch`.
- [ ] No unbounded loops, no recursion, no run-time `malloc`.
- [ ] ISRs short: no parsing, maths, printf, malloc, waits; flags cleared; `FromISR` APIs; data handed over by queue / ring buffer.
- [ ] Shared ISR/task data protected; multi-byte reads atomic.
- [ ] RTOS: one job per task, fixed-rate loops, priorities by criticality, one owner per peripheral, timeouts on waits, stack measured, health monitor.
- [ ] Timers wrap-safe; no long blocking delays; loop time measured.
- [ ] Inputs defined (pull-ups), debounced, range-checked; broken-wire detection on analog sensors.
- [ ] Outputs safe at power-up and on error; hardware interlock for dangerous outputs.
- [ ] Watchdog on; reset reason and firmware version logged; settings with CRC and safe defaults.
- [ ] Communication has framing, CRC, timeouts, limited retries; received data validated.
- [ ] Memory report checked, 20-30% margin; no float printf on small MCUs unless needed.
- [ ] No secrets in code; OTA signed with rollback (if OTA exists); debug port locked for production.
- [ ] Unit tests for logic; fault tests done on hardware; test plan written.
- [ ] Documents match the code: pin map, drawings, task / ISR tables, error codes, changelog.
