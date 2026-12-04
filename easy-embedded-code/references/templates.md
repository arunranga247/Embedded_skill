# Templates

Copy these and fill them in. They are written in C; for Arduino C++ the same ideas apply
(`settings.h`, `pins.h`, one `.cpp/.h` per thing, `setup()` / `loop()` reading like a story).

Contents
1. File header
2. Function header
3. config/settings.h
4. config/pins.h
5. Module header (.h) and source (.c)
6. State machine with its drawing
7. Non-blocking timer helper
8. Error codes (enum + docs table)
9. main.c that reads like a story
10. README.md
11. HOW_TO_CHANGE.md
12. CHANGELOG.md

---

## 1. File header

```c
/* =============================================================================
 * FILE:     pump.c
 * WHAT:     Starts, watches and stops the main water pump.
 * HARDWARE: Pump contactor relay on PIN_RELAY_PUMP, "pump running" contact on
 *           PIN_INPUT_PUMP_RUNNING (see config/pins.h).
 * CHANGE:   Times and limits are in config/settings.h (search "PUMP_").
 * SAFETY:   DANGER: this file switches a 7.5 kW motor. Read the state drawing
 *           below before changing anything.
 *
 * HOW IT WORKS (short):
 *   pump_update() is called every loop. It never waits; it checks the time and
 *   moves between states. See the drawing above pump_update().
 * ===========================================================================*/
```

## 2. Function header

```c
/* Read the line pressure from the 4-20 mA sensor.
 * Returns: pressure in bar (0.0 - 16.0).
 * Errors:  returns false and sets ERROR_PRESSURE_SENSOR_WIRE_BROKEN if the
 *          current is below 3.8 mA (a broken wire, not zero pressure).
 * Note:    takes about 1 ms (8 ADC readings averaged). Not for interrupts. */
bool pressure_read_bar(float *out_pressure_bar);
```

## 3. config/settings.h

```c
/* =============================================================================
 * FILE:  config/settings.h
 * WHAT:  Every value a person may want to change, in one place.
 * HOW:   Change the number after #define. Keep inside the "Safe range".
 *        Rebuild and flash. A value outside the range stops the build with a
 *        message, so a typing mistake cannot reach the device.
 * ===========================================================================*/
#ifndef SETTINGS_H
#define SETTINGS_H

/* ===== SECTION: Pressure limits ===== */

/* CHANGE HERE: pressure below which the jockey pump should start.
 * Unit: bar x 10 (65 = 6.5 bar). Safe range: 30 - 120.
 * ASSUMPTION: 6.5 bar, from typical site; confirm from the pressure switch label. */
#define PRESSURE_JOCKEY_START_BAR_X10      (65U)

/* ===== SECTION: Pump timing ===== */

/* CHANGE HERE: how long to wait for the main pump "running" signal.
 * Unit: milliseconds. Safe range: 5000 - 30000. Default 15000 (15 s). */
#define PUMP_MAIN_START_TIMEOUT_MS         (15000U)

/* ===== SECTION: Build-time checks (do not change) ===== */
_Static_assert(PRESSURE_JOCKEY_START_BAR_X10 >= 30U && PRESSURE_JOCKEY_START_BAR_X10 <= 120U,
               "PRESSURE_JOCKEY_START_BAR_X10 must be 30..120 (3.0..12.0 bar)");
_Static_assert(PUMP_MAIN_START_TIMEOUT_MS >= 5000U && PUMP_MAIN_START_TIMEOUT_MS <= 30000U,
               "PUMP_MAIN_START_TIMEOUT_MS must be 5000..30000 ms");

#endif /* SETTINGS_H */
```

Tip: whole numbers with a scale in the name (`_BAR_X10`, `_MV`) avoid float surprises on small
MCUs and are easy to type. Say the scale in the comment.

## 4. config/pins.h

```c
/* =============================================================================
 * FILE:  config/pins.h
 * WHAT:  Every pin, in one place. If a wire moves, change it only here.
 * HARDWARE: Matches docs/pin_map.md. Update both together.
 * ===========================================================================*/
#ifndef PINS_H
#define PINS_H

/*  Pin           | Connected to                 | Dir | Active | Note
 *  --------------+------------------------------+-----+--------+------------------
 *  PA0           | Pressure sensor 4-20 mA      | AI  |   -    | 250 ohm to GND
 *  PB3           | Relay: main pump test valve  | DO  |  HIGH  | DANGER: opens valve
 *  PB4           | Fire alarm panel FIRE contact| DI  |  LOW   | dry contact, pull-up
 */
#define PIN_PRESSURE_SENSOR_ADC      (0U)   /* HARDWARE: PA0 = ADC channel 0 */
#define PIN_RELAY_TEST_VALVE         (3U)   /* HARDWARE: PB3 */
#define PIN_INPUT_FIRE_ALARM         (4U)   /* HARDWARE: PB4, LOW = fire */

#endif /* PINS_H */
```

## 5. Module header (.h) and source (.c)

```c
/* pump.h - public functions of the pump module. Other files use only these. */
#ifndef PUMP_H
#define PUMP_H
#include <stdbool.h>
#include <stdint.h>

void pump_init(void);                 /* Call once at startup. Pump OFF. */
void pump_update(uint32_t now_ms);    /* Call every loop. Never waits.   */
void pump_request_start(void);        /* Ask the pump to start.          */
bool pump_is_running(void);           /* true = running signal is ON.    */

#endif /* PUMP_H */
```

In the `.c` file: everything not in the `.h` is `static` (private), so readers know what other
files can touch. Order inside the file: header, includes, private constants, private variables,
private functions, public functions. Use `/* ===== SECTION: ... ===== */` between groups.

## 6. State machine with its drawing

Put the drawing right above the function and the same drawing in `docs/states.md`.

```c
/* PUMP STATE MACHINE
 *
 *            pump_request_start()
 *   +------+ ------------------> +-----------+  running signal ON  +---------+
 *   | IDLE |                     | STARTING  | ------------------> | RUNNING |
 *   +------+ <------------------ +-----------+                     +---------+
 *      ^      stop / reset             |                                |
 *      |                               | no signal after                | running signal
 *      |                               | PUMP_MAIN_START_TIMEOUT_MS     | lost
 *      |                               v                                v
 *      |   reset by technician    +---------+  <------------------------+
 *      +------------------------- |  FAULT  |
 *                                 +---------+
 */
typedef enum
{
    PUMP_STATE_IDLE = 0,
    PUMP_STATE_STARTING,
    PUMP_STATE_RUNNING,
    PUMP_STATE_FAULT
} pump_state_t;

static pump_state_t pump_state = PUMP_STATE_IDLE;
static uint32_t     state_started_ms = 0U;

static void pump_change_state(pump_state_t new_state, uint32_t now_ms)
{
    log_info("[PUMP] %s -> %s", pump_state_name(pump_state), pump_state_name(new_state));
    pump_state       = new_state;
    state_started_ms = now_ms;
}

void pump_update(uint32_t now_ms)
{
    switch (pump_state)
    {
        case PUMP_STATE_IDLE:
            /* Nothing to do until someone calls pump_request_start(). */
            break;

        case PUMP_STATE_STARTING:
            if (pump_running_signal_is_on())
            {
                pump_change_state(PUMP_STATE_RUNNING, now_ms);
            }
            else if (timer_has_passed(now_ms, state_started_ms, PUMP_MAIN_START_TIMEOUT_MS))
            {
                error_report(ERROR_PUMP_DID_NOT_START);
                pump_change_state(PUMP_STATE_FAULT, now_ms);
            }
            break;

        case PUMP_STATE_RUNNING:
            if (!pump_running_signal_is_on())
            {
                error_report(ERROR_PUMP_STOPPED_UNEXPECTEDLY);
                pump_change_state(PUMP_STATE_FAULT, now_ms);
            }
            break;

        case PUMP_STATE_FAULT:
        default:
            /* DANGER: stay here until a technician resets. Do not auto-restart. */
            break;
    }
}
```

## 7. Non-blocking timer helper

```c
/* true when at least wait_ms has passed since started_ms.
 * WHY: (now - start) with unsigned numbers stays correct when the millisecond
 *      counter rolls over from 4294967295 back to 0 (about every 49 days). */
static inline bool timer_has_passed(uint32_t now_ms, uint32_t started_ms, uint32_t wait_ms)
{
    return (uint32_t)(now_ms - started_ms) >= wait_ms;
}
```

## 8. Error codes

```c
/* errors.h - every error the device can report. Keep in the same order as
 * docs/error_codes.md. Never reuse or renumber an old code (old logs use them). */
typedef enum
{
    ERROR_NONE                         = 0,
    ERROR_PRESSURE_SENSOR_WIRE_BROKEN  = 1,
    ERROR_PUMP_DID_NOT_START           = 2,
    ERROR_PUMP_STOPPED_UNEXPECTEDLY    = 3,
    ERROR_MODEM_NO_NETWORK             = 4
} error_code_t;
```

`docs/error_codes.md`:

```markdown
| Code | Name | What it means | What to check | LED |
|---|---|---|---|---|
| 1 | PRESSURE_SENSOR_WIRE_BROKEN | Sensor current below 3.8 mA | Sensor cable, 24 V supply to sensor | 1 blink |
| 2 | PUMP_DID_NOT_START | No running signal within the time limit | Pump panel in AUTO? Trip? Contactor? | 2 blinks |
| 3 | PUMP_STOPPED_UNEXPECTEDLY | Running signal went off by itself | Overload trip, power cut | 3 blinks |
| 4 | MODEM_NO_NETWORK | No mobile network | Antenna, SIM, signal | 4 blinks |
```

## 9. main.c that reads like a story

```c
int main(void)
{
    board_init();          /* clocks, pins, watchdog - chip specific, in hal/ */
    settings_check();      /* stop with an error LED if settings are invalid  */
    inputs_init();
    pump_init();
    modem_init();
    log_info("[MAIN] Started. Firmware %s", FIRMWARE_VERSION);

    while (true)
    {
        uint32_t now_ms = time_now_ms();

        inputs_update(now_ms);     /* 1. Read switches and sensors       */
        pump_update(now_ms);       /* 2. Decide what the pump should do  */
        alarms_update(now_ms);     /* 3. Raise or clear alarms           */
        modem_update(now_ms);      /* 4. Send data when it is time       */
        leds_update(now_ms);       /* 5. Show status to people           */

        watchdog_feed();           /* WHY: if any step above hangs, the chip resets */
    }
}
```

## 10. README.md

```markdown
# <Device name>
What it does in 2-3 sentences.

## Picture
(block diagram)

## Build and flash
1. Install <tool + version>.
2. Open <project file>.
3. Build: <button / command>.
4. Connect <programmer> to <connector>, flash: <button / command>.

## First power-up: what you should see
- Green LED blinks once per second = running normally.
- Serial log at 115200 baud shows "[MAIN] Started".

## More
- Change settings: HOW_TO_CHANGE.md
- Find a file: PROJECT_MAP.md
- Error codes: docs/error_codes.md
```

## 11. HOW_TO_CHANGE.md

Recipes in numbered steps. Include at least: change a setting, move a pin, add a new input,
read the log, flash new firmware, what NOT to change without an engineer.

```markdown
## Change the pump start time limit
1. Open config/settings.h.
2. Search for PUMP_MAIN_START_TIMEOUT_MS.
3. Change the number (milliseconds, between 5000 and 30000).
4. Build. If you see "must be 5000..30000 ms", the number is outside the safe range.
5. Flash, then test: start the pump and watch the log for "[PUMP] STARTING -> RUNNING".

## Do NOT change without an engineer
- Anything marked DANGER:
- hal/ folder (chip registers)
```

## 12. CHANGELOG.md

```markdown
## 1.2.0 - 2026-12-04
- Changed: main pump start limit 10 s -> 15 s (site pumps are slower). File: settings.h
- Added: error 4 MODEM_NO_NETWORK.
```
