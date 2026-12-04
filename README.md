<p align="center">
  <img src="assets/banner.svg" alt="Easy Embedded Code - an agent skill for firmware anyone can read, change and fix" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Agent-Skill-d97757?style=for-the-badge" alt="Agent Skill">
  <img src="https://img.shields.io/badge/Language-C%20%2F%20C%2B%2B%20%2F%20MicroPython-00599C?style=for-the-badge" alt="C / C++ / MicroPython">
  <img src="https://img.shields.io/badge/MCU-STM32%20%7C%20ESP32%20%7C%20Arduino%20%7C%20AVR%20%7C%20RP2040-3ddc97?style=for-the-badge" alt="Supported MCUs">
  <img src="https://img.shields.io/badge/PRs-welcome-5ab0ff?style=for-the-badge" alt="PRs welcome">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="MIT License">
</p>

<p align="center"><b>Firmware outlives the person who wrote it.</b><br>
This skill makes AI-assisted embedded code that a technician, a beginner, or a new developer
can read like a story, change safely in one place, and fix with the help of drawings.</p>

---

## Why this skill?

Most firmware is written by one expert and maintained by everyone else. The usual problems:

| Problem in the field | What this skill does about it |
|---|---|
| "Where do I change the pump timeout?" | Every changeable value lives in **one `settings.h`**, marked `CHANGE HERE:` with its **unit and safe range** |
| A typo sends a wrong value to the device | **Build-time checks** (`static_assert`) stop the build with a plain message |
| Nobody knows which wire goes to which pin | **One `pins.h`** plus a **pin map table** and **wiring drawing** |
| The logic is a maze of `if`s and flags | Behaviour is a **drawn state machine**: the drawing sits right above the `switch` that implements it |
| `x = (p*10)>>3; // calc` | **Names with units** (`pressure_bar_x10`, `timeout_ms`) and comments that explain **why** |
| A fault in the field is a mystery | Every error has a **code, a plain log line, an LED blink pattern** and a row in `error_codes.md` |
| A new developer (or AI) gets lost | **`PROJECT_MAP.md`** and searchable tags let anyone find the right file in seconds |
| "It resets randomly on site" | A **7-step problem-solving method** and a table of common embedded faults: find the cause with evidence, fix it, leave a guard |
| Repo full of build files, passwords, "final_v2" | **Git rules**: `.gitignore` for every IDE, secrets kept out, one version number, clear commit messages, releases |
| Code that only an expert can review | **Expert rules built in**: architecture layers, C rules, interrupts, RTOS, hardware, reliability, OTA, testing |

## How it works

```mermaid
flowchart LR
    A[1. Understand<br>the hardware] --> B[2. Draw first<br>block, pins, states]
    B --> C[3. Standard<br>project layout]
    C --> D[4. Write simple<br>readable code]
    D --> E[5. Human docs<br>map, how-to, errors]
    E --> F[6. Checklist +<br>plain explanation]
```

1. **Understand the hardware.** The skill writes down what the device does in plain words, a pin map, and a block diagram.
2. **Draw before coding.** State machines, flowcharts and timing as plain-text drawings, which work inside code comments, in Git, and in any editor.
3. **Standard layout.** Settings, pins, one file per real thing (`pump.c`, `pressure_sensor.c`), chip-specific code kept separate.
4. **Readable code.** Small flat functions, no clever tricks, non-blocking timers, safe state on power-up and on error.
5. **Human documents.** `README.md`, `PROJECT_MAP.md`, `HOW_TO_CHANGE.md`, `error_codes.md`, `CHANGELOG.md`.
6. **Check and explain.** A final checklist, then a plain summary with the drawing, a "what you can change" list, assumptions, and test steps.

## Expert knowledge built in

The skill works on its own and carries what experienced firmware engineers do, explained simply:

| Area | Examples of what the skill applies |
|---|---|
| Architecture | Small layout for small projects; `app / module / interface / bsp / platform` layers for products; one-way dependencies |
| C rules | Fixed-size types, `static` / `const` / `volatile` used correctly, checked return values, one error enum, no `malloc`, bounded loops |
| Interrupts | Fast in, fast out; ring buffers; `FromISR` APIs; priorities by importance; safe shared data |
| RTOS | One task one job, drift-free loops, one owner per peripheral, timeouts on every wait, health monitor, task table |
| Hardware | Pull-ups, debounce, opto-isolation, 4-20 mA broken-wire detection, relay drivers, RS-485 termination |
| Field reliability | Watchdog, reset reason, safe state, settings with CRC and two copies, flash wear, retries with limits |
| Communication | Framing, CRC, timeouts, byte order, Modbus timing, MQTTS with offline buffering |
| OTA & security | A/B slots with rollback, signed images, no secrets in code, locked debug port |
| Testing & release | PC unit tests, fault tests, soak tests, factory test mode, release checklist |

## Python on devices too

Same rules for **MicroPython**, **CircuitPython** and **Python on Raspberry Pi / embedded Linux**:
`settings.py` with safe-range checks at start-up, `pins.py`, one module per real thing,
wrap-safe `ticks_diff` timers, tiny interrupt handlers (`micropython.schedule`), `asyncio` jobs,
watchdog and reset-reason logging, safe-boot, few flash writes, `secrets.py` kept out of git,
`mpremote` deploy steps, PC tests with `pytest`, and `systemd` services on Linux.

## Finding and solving problems

When something "does not work", the skill does not guess. It follows a 7-step method:
describe -> collect evidence -> reproduce -> split hardware/software -> list causes -> test one
at a time -> fix the cause and leave a guard. It then reports **Problem, Cause, Fix, Checked,
Prevent**, and adds the symptom to a `troubleshooting.md` table so a technician can solve it
next time. Includes `git bisect` steps to find which change broke it.

## Tidy on git

Every project comes ready for GitHub: `.gitignore` for PlatformIO / STM32CubeIDE / ESP-IDF /
Keil / IAR / MPLAB, `.gitattributes`, `secrets.example.h` instead of real passwords, one
`FIRMWARE_VERSION` matching the git tag, plain commit messages (`fix: debounce fire input`),
releases with binaries and checksums, and a pull-request checklist.

## The project layout the skill creates

```
project/
├── README.md            What it does, block diagram, how to build and flash
├── PROJECT_MAP.md       Every file in one line + "where to change what"
├── HOW_TO_CHANGE.md     Step-by-step recipes for common changes
├── CHANGELOG.md         What changed, when, why (plain words)
├── docs/
│   ├── pin_map.md       Pin table + wiring drawing
│   ├── states.md        State machine drawings
│   └── error_codes.md   Every error: code, meaning, what to check
├── config/
│   ├── settings.h       ALL changeable values: units, safe range, default
│   └── pins.h           ALL pin numbers in one place
└── src/
    ├── main.c           Short. Reads like a story
    ├── <thing>.c/.h     One file per real thing
    └── hal/             Chip-specific code only
```

Small Arduino sketches get a lighter version of the same idea.

## Searchable markers

Search for one tag and find every place of that kind, in any editor:

| Tag | Meaning |
|---|---|
| `CHANGE HERE:` | A value people are expected to change |
| `DANGER:` | Safety-critical: explains the risk before you touch it |
| `HARDWARE:` | Depends on wiring or chip |
| `ASSUMPTION:` | Guessed value; confirm on site |
| `TODO:` | Not finished, and what is missing |
| `WHY:` | Reason for a non-obvious decision |

## Installation

The skill uses the standard `SKILL.md` folder format for AI coding agents. Copy the
`easy-embedded-code` folder into the skills folder your tool reads. The commands below use
`~/.agents/skills` as the example; change the folder if your tool's documentation names another.

**Windows (PowerShell)**

```powershell
git clone https://github.com/arunranga247/Embedded_skill.git
$skills = "$env:USERPROFILE\.agents\skills"     # change if your tool uses another folder
New-Item -ItemType Directory -Force $skills | Out-Null
Copy-Item -Recurse Embedded_skill\easy-embedded-code $skills
```

**macOS / Linux**

```bash
git clone https://github.com/arunranga247/Embedded_skill.git
SKILLS=~/.agents/skills                          # change if your tool uses another folder
mkdir -p "$SKILLS"
cp -r Embedded_skill/easy-embedded-code "$SKILLS/"
```

**One project only:** copy the folder into the project's own skills folder instead.

**Web apps that accept skill uploads:** zip the `easy-embedded-code` folder (the folder itself
at the top of the zip) and upload it in the app's skills settings.
## Try it

The skill turns on by itself for firmware work. Some prompts to try:

> Write ESP32 code that reads a 4-20 mA pressure sensor and a fire alarm dry contact, and blinks an error code on the LED. My technician must be able to change the limits.

> Here is my STM32 relay controller code. Clean it up and explain it to my team, who are not programmers.

> Draw the state machine for this pump controller and add it to the docs.

> My ESP32 board resets every few hours on site but works fine on my desk. Help me find why.

> Put my STM32CubeIDE project on GitHub properly. There is a WiFi password in main.c.

> MicroPython on a Raspberry Pi Pico: count pulses from a water flow meter and show litres per minute. Keep it simple for my team.

You can also ask for it by name: *"Use the easy-embedded-code skill."*

## Works well with

The skill is complete on its own, and it also works alongside other embedded skills (coding
style, architecture, RTOS, interrupt design). When two rules conflict, it picks the **safer**
one first, then the **simpler** one.

## What's in this repository

```
easy-embedded-code/
├── SKILL.md                  The workflow, readability rules and final checklist
└── references/
    ├── templates.md          File header, settings.h, pins.h, module, state machine,
    │                         timer, error codes, main.c, README, HOW_TO_CHANGE, CHANGELOG
    ├── diagrams.md           Plain-text drawing guide: block, wiring, state machine,
    │                         flowchart, timing, RS-485 / I2C bus, optional Mermaid
    ├── expert-rules.md       Architecture, C, ISR, RTOS, hardware, reliability, protocols,
    │                         memory, low power, OTA/security, testing, production, review
    ├── debugging.md          7-step problem solving, common faults table, git bisect,
    │                         fix report, troubleshooting template
    ├── git.md                .gitignore / .gitattributes, secrets, versions, releases,
    │                         commit messages, branches, pull request checklist
    └── python.md             MicroPython, CircuitPython and embedded Linux Python:
                              layout, settings, timing, IRQs, asyncio, deploy, tests
```

## Contributing

Ideas, fixes and new templates are welcome. Open an issue or a pull request and describe the
problem it solves for the person who has to maintain the code.

## License

[MIT](LICENSE): free to use, change and share, including in commercial products. Keep the
licence notice in copies of the skill.
