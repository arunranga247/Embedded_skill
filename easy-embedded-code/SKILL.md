---
name: easy-embedded-code
description: Write, change, review or explain embedded firmware (C / C++ for STM32, ESP32, Arduino, AVR, PIC, RP2040, FreeRTOS or bare-metal, and Python: MicroPython, CircuitPython, Raspberry Pi / embedded Linux) so it is simple, explained with drawings (block diagrams, pin maps, state machines, flowcharts in plain text), and easy to maintain by technicians and beginners, not only experts. Also makes the project easy for the next developer or AI assistant to find their way around later (project map, settings in one file, searchable markers). Use this skill whenever the user asks for microcontroller / firmware / embedded / MicroPython / CircuitPython / Raspberry Pi GPIO / IoT device / sensor / relay / Modbus / RS-485 / GPIO / PLC-like logic code, wants code "easy to understand", "easy to maintain", "simple", "for non-technical people", wants diagrams or documentation for firmware, hands over an existing firmware project to clean up, explain or document, reports a firmware or device problem to find and fix (resets, wrong readings, no Modbus reply, works on bench but not on site), or wants a firmware project arranged on git / GitHub (.gitignore, versions, releases, commit messages, keeping passwords out), even if they do not say "skill" or "readable".
---

# Easy Embedded Code

Firmware usually outlives the person who wrote it. The next person to open it is often a
technician, a junior engineer, or an AI assistant in a new session with no memory of the last one.
This skill makes code that those people can read like a story, change safely in one place,
and fix with the help of drawings, without needing to be an expert.

The goal, in order of importance:

1. **Safe and correct.** Simple code is easier to make correct; never trade safety for simplicity.
2. **Easy to read.** A beginner should understand what each file and function does from its name and comment.
3. **Easy to change.** Every value a person may want to change lives in one settings file, with units and safe ranges.
4. **Easy to find.** A project map and consistent markers let a person (or an AI assistant) jump to the right place in seconds.
5. **Explained with pictures.** A drawing next to the code shows the wiring, the flow and the states.
6. **Easy to fix.** Problems are found with evidence and fixed at the cause, and the fix leaves a guard behind.
7. **Tidy on git.** Anyone can clone, build, see which version is in the field, and read why each change was made.

This skill is complete on its own: `references/expert-rules.md` holds the practice of
experienced embedded developers (architecture layers, C rules, interrupts, RTOS, timing,
hardware interfacing, field reliability, protocols, memory, low power, OTA and security,
testing, production, review). If separate embedded skills are also installed (for example
embedded-cstyle, embedded-architecture, embedded-rtos-design, embedded-isr-design,
embedded-documentation), they agree with it. If two rules conflict, choose the safer one,
then the simpler one.

## Which reference to read

| Task | Read |
|---|---|
| New project, new module, choosing folder layout | `references/templates.md`, `references/expert-rules.md` section 1 |
| Writing C code of any kind | `references/expert-rules.md` section 2 |
| Interrupt handlers, DMA, ring buffers | `references/expert-rules.md` section 3 |
| FreeRTOS / CMSIS-RTOS / Zephyr tasks | `references/expert-rules.md` section 4 |
| Sensors, relays, RS-485, I2C, power | `references/expert-rules.md` section 6 |
| Anything that will run in the field | `references/expert-rules.md` sections 7, 8, 11 |
| Drawings | `references/diagrams.md` |
| Bug, reset, wrong reading, "does not work" | `references/debugging.md` |
| Git, GitHub, versions, releases, secrets | `references/git.md` |
| Reviewing someone's firmware | `references/expert-rules.md` section 15 |
| MicroPython, CircuitPython, Python on Raspberry Pi / embedded Linux | `references/python.md` (same ideas, Python templates) |

Read only what the task needs; each file has a contents list at the top. The examples in this
file are in C; for Python projects apply the same rules using the Python versions in
`references/python.md` (settings.py, pins.py, wrap-safe ticks, IRQ rules, deploy steps).

---

## Workflow

Follow these steps for new projects. For a small change in an existing project, do steps 1, 4,
5 (only the parts touched), 6 and 7. For a bug or "it does not work", use the problem-solving
section below first.

### Step 1: Understand the hardware and the job

Before writing code, write down (in the reply or in `docs/`):

- What the device must do, in 3-6 short sentences a shop-floor person would understand.
- The **pin map** table: pin, connected to, direction, signal type, active level, note.
- A **block diagram** (plain-text drawing) of the MCU and everything wired to it.

If something important is unknown (pin numbers, sensor type, voltage), make a clear,
labelled assumption in `config/` (marked `ASSUMPTION:`) and tell the user, rather than stopping.

### Step 2: Draw before you code

Draw the behaviour first, because a drawing is much easier to check with the user than code:

- **State machine** drawing for anything with modes (idle / running / fault / test).
- **Flowchart** for a sequence of steps (startup, a test procedure).
- **Timing / sequence** drawing for communication (sensor read, modem, Modbus).

Use plain-text (ASCII) drawings: they work inside code comments, in any editor, in Git, and in
a terminal, with no tools. Mermaid is fine as an extra in Markdown docs. Patterns and ready
examples are in `references/diagrams.md`. Read it when you need to draw.

### Step 3: Lay out the project

Use this layout (shrink it for tiny Arduino sketches, but keep the idea: settings separate,
one file per thing):

```
project/
├── README.md            What it does, block diagram, how to build and flash
├── PROJECT_MAP.md       Every file in one line + "where to change what"  (for people AND AI assistants)
├── HOW_TO_CHANGE.md     Step-by-step recipes for common changes
├── CHANGELOG.md         What changed, when, why (plain words)
├── .gitignore           Keeps build files and secrets out of git (see references/git.md)
├── .gitattributes       Stops line-ending noise; marks binary files
├── docs/
│   ├── pin_map.md       Pin table + wiring drawing
│   ├── states.md        State machine drawings
│   ├── error_codes.md   Every error: code, meaning, what to check
│   └── troubleshooting.md  Symptom -> what to check, for technicians
├── config/
│   ├── settings.h       ALL changeable values: units, safe range, default
│   ├── pins.h           ALL pin numbers in one place
│   ├── version.h        FIRMWARE_VERSION, printed at boot, matches the git tag
│   └── secrets.example.h  Fake WiFi/keys/phone numbers; real secrets.h is not committed
└── src/
    ├── main.c           Short. Reads like a story: setup, then loop of named steps
    ├── <thing>.c/.h     One file per real thing: pump.c, pressure_sensor.c, modem.c, leds.c
    └── hal/             Chip-specific code only (registers, vendor HAL calls)
```

Why: a person looking for "the pump" opens `pump.c`; a person changing a limit opens
`settings.h`; a person changing wiring opens `pins.h`. Nobody has to search the whole project.

For bigger projects (several boards or MCUs, an RTOS, a team, unit tests), use the layered
layout in `references/expert-rules.md` section 1 (app / module / interface / bsp / platform).
Keep the same human files (settings, pins, PROJECT_MAP, drawings) on top of it.

### Step 4: Write the code with the readability rules

See the rules section below and the templates in `references/templates.md` (file header,
module, settings file, state machine, error codes). Read the templates before writing the
first file of a new project.

### Step 5: Write the human documents

Create or update `README.md`, `PROJECT_MAP.md`, `HOW_TO_CHANGE.md`, `docs/error_codes.md`
and `CHANGELOG.md` using the templates. Keep sentences short. Explain any technical word the
first time it appears (for example: "debounce = ignore the fast flicker when a switch
contact closes").

### Step 6: Check, then explain to the user

Run the checklist at the end of this file. Then reply to the user with:

1. What the code does (2-4 plain sentences).
2. The main drawing (block or state diagram).
3. "What you can change" list: setting name, file, what it does.
4. Anything assumed or still unknown.
5. How to test it on the real hardware, step by step.

### Step 7: Arrange it for git

Make the project ready for git so anyone can clone and build it. Details and templates are in
`references/git.md`; read it when creating a project, preparing it for GitHub, or cleaning up a
repository.

- Add `.gitignore` (build outputs, IDE files, `secrets.h`) and `.gitattributes`.
- Put real passwords, keys and phone numbers in `secrets.h` (not committed) and commit
  `secrets.example.h` with fake values. Once a secret is pushed it stays in history.
- Keep one `FIRMWARE_VERSION` in `config/version.h`, print it at boot, and match it to a git tag
  for releases. Binaries go to Releases, not into the code history.
- Suggest a commit message in the form `type: what (why)`, one change per commit.

Commit, push, tag or create branches only when the user asks; preparing the files is always fine.

---

## Finding and solving problems

When the user reports a bug or "it does not work", do not start by changing code. Follow the
7-step method in `references/debugging.md` (read it now): describe the problem in one sentence,
collect evidence (log, error code, LED, firmware version, what changed), reproduce it, split
hardware from software, list likely causes with how to prove each, test one at a time, then fix
the cause with the smallest change and leave a guard (check, log or error code) behind.

Why: in embedded work the same symptom (a reset, a wrong reading) has many possible causes,
some electrical. Guessing wastes days and can hide a real fault, like a pump that starts too
slowly being "fixed" by a longer timeout.

Report the result as: Problem, Cause (with evidence), Fix, How it was checked, What prevents it
next time, and anything still unproven. If the cause is not proven, say so and give the next
test. Add the symptom to `docs/troubleshooting.md` so a technician can solve it next time
without an engineer.

---

## Readability rules

These are the rules that make the biggest difference for non-expert readers. Each has a reason;
apply the reason when a case is not covered.

### Names say what they are, with units

- Use full words: `pressure_bar`, `pump_start_delay_ms`, `battery_voltage_mv`, `is_fire_alarm_active`.
  Why: a name with its unit prevents the most common field bug, mixing seconds and milliseconds.
- Functions are verb + thing: `pump_start()`, `pressure_read_bar()`, `leds_show_error()`.
- Booleans read as yes/no questions: `is_`, `has_`, `can_`.
- Module prefix on everything public in a module (`pump_...`), so search finds all of it.
- Allowed short forms only: `ms`, `us`, `mv`, `ma`, `bar`, `adc`, `uart`, `i2c`, `spi`, `gpio`,
  `rx`, `tx`, `id`, `max`, `min`. Anything else: write it out.

### Every number has a name

No unexplained numbers in logic. Put them in `config/settings.h` with unit, safe range and the
reason for the default:

```c
/* CHANGE HERE: how long the main pump must take to start before we call it failed.
 * Unit: milliseconds. Safe range: 5000 - 30000. Default 15000 (15 s), from site test sheet. */
#define PUMP_MAIN_START_TIMEOUT_MS   (15000U)
```

Add compile-time checks so a wrong edit fails at build time instead of in the field:

```c
_Static_assert(PUMP_MAIN_START_TIMEOUT_MS >= 5000U && PUMP_MAIN_START_TIMEOUT_MS <= 30000U,
               "PUMP_MAIN_START_TIMEOUT_MS must be 5000..30000 ms - see settings.h");
```

### Comments explain WHY, in plain English

- Every file starts with the header from `references/templates.md`: what it does, what hardware
  it touches, where to change things, and a small drawing if it helps.
- Every function has a short header: what it does, inputs with units, what it returns, and
  anything surprising (blocking? called from interrupt? safe to call twice?).
- Inside functions, comment the reason, not the obvious action.
  Bad: `i++; // add 1 to i`. Good: `// Wait 3 readings in a row so one noisy reading cannot start the pump.`
- Short sentences, common words. Explain jargon once.
- Keep code identifiers in English. If the user wants comments or docs in another language
  (for example Hindi), add them in the docs and the file headers, keep code names in English.

### Searchable markers (for people and AI assistants)

Use these exact tags so `grep` / search finds every place of a kind:

| Tag | Meaning |
|---|---|
| `CHANGE HERE:` | A value or line people are expected to change |
| `DANGER:` | Safety-critical: changing this can hurt people or equipment. Explain the risk |
| `HARDWARE:` | Depends on wiring or chip; must change if hardware changes |
| `ASSUMPTION:` | Value guessed; confirm on site |
| `TODO:` | Not finished. Say what is missing |
| `WHY:` | Explanation of a non-obvious decision |

Divide long files into sections with the same marker so they are easy to jump to:

```c
/* ===== SECTION: Pump start and stop ===== */
```

### Keep functions small and flat

- One job per function; aim for under about 40 lines, nesting at most 3 levels.
  Why: a beginner can hold one screen in their head; they cannot hold three.
- Return early for errors instead of deep `if` nesting.
- No clever tricks: no macro magic, no pointer arithmetic games, no packed one-line
  expressions, no bit-twiddling in logic. If bit operations are needed (registers), wrap them in
  a named function in `hal/`: `relay_set(RELAY_PUMP, true)` instead of `PORTB |= (1<<3)`.
- No dynamic memory (`malloc`) in firmware. Fixed arrays with a named size.

### C basics every expert uses

- Fixed-size types (`uint8_t`, `int32_t`, `uint32_t`) and `bool`, because `int` changes size between chips.
- `static` for everything private to a file, `const` for everything that never changes,
  `volatile` only for data shared with interrupts, DMA or hardware registers.
- Check pointers for `NULL` and check every return value; one project-wide `error_t` enum.
- Every loop has a limit or a timeout; no recursion; every `switch` has a safe `default:`.
- Logic code never calls the chip's HAL directly; it calls a named function in `hal/` (or an
  interface, in bigger projects). This keeps the logic readable, testable on a PC and portable.
- Interrupt handlers only capture the event (store a byte, set a flag) and return; the work happens
  in the main loop or a task. Details: `references/expert-rules.md` sections 3 and 4.

### Behaviour as a drawn state machine

For anything with modes, use one `switch` on a named `enum` state, with the drawing directly
above it in a comment, and the same drawing in `docs/states.md`. Name states in plain words
(`STATE_WAITING_FOR_PRESSURE`, not `ST3`). Log every state change. Template in
`references/templates.md`.

Why: the drawing and the `switch` match line by line, so a reader can check the code against
the picture, and a field log of state changes tells what happened.

### Never block, and say so

Use non-blocking timers (`now_ms - started_ms >= TIMEOUT_MS`, which also handles timer
wrap-around) instead of long `delay()`, and explain it once in the file header. If a delay is
truly needed (a few microseconds for hardware), comment `WHY:`.

### Errors are visible and explained

- Every error has a number and a plain name in one `enum`, and a row in `docs/error_codes.md`:
  code, what it means, what the technician should check, LED blink pattern.
- Show errors somewhere a person can see: LED blink code, display, or serial log.
- Serial logs read like sentences with a module tag:
  `[PUMP] Main pump started after 8.2 s (limit 15 s) - PASS`.
- Check the return value of every call that can fail; on failure, log it and go to a safe state.

### The code belongs to the user's team

Write everything as the user's own engineering work. Do not mention the assistant's own name, its maker, "AI",
or any tool name in code, comments, file headers, documents, README, changelog,
commit messages or pull requests: no "generated by" notes and no AI `Co-Authored-By` lines.
Use the user's company or project name, or no author at all, unless the user asks otherwise.

Why: the next reader needs to know about the device, not about the tool that helped write it,
and the deliverable must be ready to hand to a customer, auditor or tender as the team's work.

### Safe by default

- At power-up and after any error, outputs go to the safe state (relays off / valves closed /
  pumps left in their normal automatic mode), and the code says `DANGER:` where that matters.
- Use the watchdog, and say in a comment what it protects against.
- Inputs from the field (switches, sensors) are debounced or filtered, and range-checked
  (a 4-20 mA sensor reading below 3.8 mA means a broken wire, not zero pressure).

---

## PROJECT_MAP.md (the most useful file for new people and AI assistants)

Keep it short and always current. When you change the project, update it in the same step.

```markdown
# Project map
One line: what this firmware does.

## Files
| File | What is inside |
|---|---|
| config/settings.h | All values you may change (times, limits, phone numbers) |
| config/pins.h | All pin numbers |
| src/main.c | Startup and the main loop: read inputs, run logic, update outputs |
| src/pump.c | Pump state machine: start, check, stop, fault |

## Where to change what
| I want to... | Go to |
|---|---|
| Change a time or limit | config/settings.h, search "CHANGE HERE" |
| Move a wire to another pin | config/pins.h |
| Understand an error code | docs/error_codes.md |

## Main flow
(the block diagram or main-loop flowchart)

## Safety-critical places
Search for "DANGER:". List them here with one line each.
```

---

## Changing an existing project

1. Read `PROJECT_MAP.md` first if it exists; if not, create one from what you find. It saves
   every future session from re-reading the whole project.
2. Keep the existing style if the project has one, but add the missing basics (names with units,
   settings in one place, markers) only in code you touch, unless the user asks for a cleanup.
3. Make the smallest change that solves the problem. Explain it with a before/after drawing if
   the behaviour changes.
4. Update the drawing, `PROJECT_MAP.md`, `CHANGELOG.md` and `docs/error_codes.md` in the same step
   as the code. A drawing that no longer matches the code is worse than no drawing.

## Explaining code to a non-expert

When the user asks "what does this code do" or seems new to firmware:

- Start with the picture (block diagram or state machine), then the story in plain words.
- Use real-world comparisons when helpful (a state machine is like a traffic light: it is always
  in exactly one state and moves only when a rule says so).
- Walk through one real event end-to-end ("the fire alarm contact closes, then...").
- End with what they can safely change themselves and what needs an engineer.

---

## Final checklist

Before handing over, check each item and fix what fails:

- [ ] Pin map and block diagram exist and match `pins.h`.
- [ ] Every changeable value is in `settings.h` with `CHANGE HERE:`, unit, safe range, and a `_Static_assert`.
- [ ] No unexplained numbers in logic files.
- [ ] Every file has the header; every function has a short plain-English comment.
- [ ] Names have units where they hold a quantity.
- [ ] State machines have a drawing above the `switch`, matching state names, and log state changes.
- [ ] No long blocking delays; timers are wrap-around safe.
- [ ] Every error has a code, a log message, and a row in `docs/error_codes.md`.
- [ ] Safe state on power-up and on error; `DANGER:` marks safety-critical code.
- [ ] `PROJECT_MAP.md`, `HOW_TO_CHANGE.md`, `README.md`, `CHANGELOG.md`, `docs/troubleshooting.md` are created or updated.
- [ ] Firmware version and reset reason are logged at boot.
- [ ] `.gitignore` and `.gitattributes` exist; no build files or real secrets would be committed.
- [ ] For a bug fix: cause proven with evidence, smallest fix, guard added, `CHANGELOG.md` "Fixed" entry.
- [ ] The expert review checklist (`references/expert-rules.md` section 15) passes for the parts used (ISR, RTOS, comms, storage...).
- [ ] No assistant, AI or tool names in code, comments, docs or commit messages.
- [ ] The reply to the user includes: summary, drawing, "what you can change", assumptions, test steps.
