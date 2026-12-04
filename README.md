<p align="center">
  <img src="assets/banner.svg" alt="Easy Embedded - agent skills for firmware, schematics and PCBs anyone can read, change and fix" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Agent-Skills-d97757?style=for-the-badge" alt="Agent Skills">
  <img src="https://img.shields.io/badge/Language-C%20%2F%20C%2B%2B%20%2F%20MicroPython-00599C?style=for-the-badge" alt="C / C++ / MicroPython">
  <img src="https://img.shields.io/badge/MCU-STM32%20%7C%20ESP32%20%7C%20Arduino%20%7C%20AVR%20%7C%20RP2040-3ddc97?style=for-the-badge" alt="Supported MCUs">
  <img src="https://img.shields.io/badge/Schematic-IEC%2060617%20%7C%20IEEE%20315-e0679b?style=for-the-badge" alt="Schematic: IEC 60617, IEEE 315">
  <img src="https://img.shields.io/badge/PCB-KiCad%20%7C%20IPC%20%7C%20Gerber%20X2-8a5cf6?style=for-the-badge" alt="PCB: KiCad, IPC standards, Gerber X2">
  <img src="https://img.shields.io/badge/PRs-welcome-5ab0ff?style=for-the-badge" alt="PRs welcome">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="MIT License">
</p>

<p align="center"><b>Firmware and boards outlive the people who made them.</b><br>
These skills make AI-assisted embedded code, schematics and circuit boards that a technician, a beginner,
or a new developer can read like a story, change safely, and fix with the help of drawings.</p>

---

## Three skills

| Skill | Use it for |
|---|---|
| [**easy-embedded-code**](easy-embedded-code/SKILL.md) | Firmware in C, C++, Arduino and MicroPython: simple readable code, drawings, settings in one file, problem solving, git |
| [**easy-schematic-design**](easy-schematic-design/SKILL.md) | Schematics to IEC / IEEE standards: standard symbols, designators and values, a calculation for every value, worst-case and derating checks, ERC and review |
| [**easy-pcb-design**](easy-pcb-design/SKILL.md) | Circuit boards: schematic and layout to IPC / IEC standards, verified library parts, standard manufacturing files, review checklists and first power-up |

Install any of them. Each works on its own; together they cover the whole device, from the
schematic to the board to the code that runs on it.

---

## Why the firmware skill?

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

---

## Schematic design skill

**The schematic is the master document of a board.** Layout, parts list, firmware pin map and
every future repair come from it. `easy-schematic-design` gives **right values, proved by
calculation**, drawn so **anyone can follow them**.

```mermaid
flowchart LR
    A[1. Requirements<br>+ interface table] --> B[2. Block diagram<br>+ sheet plan]
    B --> C[3. Calculate<br>every value]
    C --> D[4. Draw to<br>the standards]
    D --> E[5. ERC + worst case<br>+ review]
    E --> F[6. PDF, BOM,<br>layout notes]
```

| Area | What the skill applies |
|---|---|
| Symbols and designators | IEC 60617 or IEEE 315 symbols (one style per drawing), IEEE 315 / ASME Y14.44 designators (R, C, U, J, K, TP...), IEC 81346 for industrial panels |
| Values | IEC 60062 codes (`4K7`, `2R2`, `100n`), IEC 60063 E-series standard values, SI units (IEC 60027) |
| Drawing rules | IEC 61082-1 / IPC-2612: signals left to right, supplies up, ground down, junction dots, no four-way junctions, net naming, no hidden power pins, ISO 5457 sheets, ISO 7200 title blocks |
| Calculations | LED, divider and ADC scaling, I2C pull-ups (UM10204), RC filters, transistor and MOSFET switches, relays, opto inputs, 4-20 mA with NAMUR NE 43 fault levels, crystal capacitors, regulators, fuses, TVS, RS-485 bias, USB-C |
| Checks | ERC messages explained, derating tables, worst-case tables, full review checklist, common schematic mistakes |
| Safety | Mains areas and isolation barriers marked with IEC 60417 symbols and ratings; separate earth, chassis and signal grounds |
| Handover | PDF, BOM, firmware pin map, layout notes (net classes, placement, keep-outs), revisions and git |

Two small Python scripts (no extra packages):

```text
python scripts/e_series.py --divider --vin 24 --vout 3.0     # resistor pair from standard values
python scripts/check_schematic.py my_project/                 # designators, values, footprints, MPNs
```

---

## PCB design skill

**A board is cheap to change on screen and expensive to change after it is made.**
`easy-pcb-design` follows published standards instead of guesses, uses standard library parts
from the web (checked against the datasheet), and produces the standard file set any factory
accepts.

```mermaid
flowchart LR
    A[1. Requirements<br>+ block diagram] --> B[2. Parts with MPN<br>+ schematic]
    B --> C[3. Verified<br>footprints]
    C --> D[4. Factory rules<br>placement, routing]
    D --> E[5. DRC + review<br>checklists]
    E --> F[6. Standard files<br>+ bring-up plan]
```

| Area | What the skill applies |
|---|---|
| Standards | IPC-2221 voltage spacing, IPC-2152 / IPC-2221 trace width, IPC-7351 footprints and names, IPC-6012 / IPC-A-600 / IPC-A-610 classes, IEC 62368-1 / 60664-1 creepage and clearance for mains, IEC 61000-4-x EMC tests |
| Standard libraries | KiCad official libraries, manufacturer CAD files, Ultra Librarian / SnapEDA / SamacSys, assembler parts: with a pin-1, pin-map, land-pattern and 3D check for every part |
| Design rules | Power input protection, regulators, decoupling, MCU block, ground plane, opto-isolated inputs, 4-20 mA, relays, RS-485 / CAN / USB, 4G and antennas, EMC / ESD, heat, mechanics, DFM / DFA / DFT, silkscreen |
| Manufacturing files | Gerber X2, Excellon PTH / NPTH, IPC-D-356 netlist, BOM, pick-and-place, fab notes template, assembly and schematic PDFs, STEP, IPC-2581; one-command export with `kicad-cli` |
| Reviews and bring-up | Schematic, layout and before-ordering checklists; first power-up plan; fault-finding method; table of common board problems; recording bodge fixes (ECOs) |
| Git for hardware | Repository layout, `.gitignore` for KiCad, revisions on the silkscreen and as tags, release zips |

Two small Python scripts (no extra packages):

```text
python scripts/trace_width.py --current 2            # 2 A, 1 oz, outer layer -> 0.78 mm minimum
python scripts/check_fab_outputs.py board_fab.zip    # missing layers, drill files, X2, BOM vs placement
```

---

## Installation

All skills use the standard `SKILL.md` folder format for AI coding agents. Copy the skill
folders into the skills folder your tool reads. The commands below use `~/.agents/skills` as the
example; change the folder if your tool's documentation names another.

**Windows (PowerShell)**

```powershell
git clone https://github.com/arunranga247/Embedded_skill.git
$skills = "$env:USERPROFILE\.agents\skills"     # change if your tool uses another folder
New-Item -ItemType Directory -Force $skills | Out-Null
Copy-Item -Recurse Embedded_skill\easy-embedded-code $skills
Copy-Item -Recurse Embedded_skill\easy-schematic-design $skills
Copy-Item -Recurse Embedded_skill\easy-pcb-design $skills
```

**macOS / Linux**

```bash
git clone https://github.com/arunranga247/Embedded_skill.git
SKILLS=~/.agents/skills                          # change if your tool uses another folder
mkdir -p "$SKILLS"
cp -r Embedded_skill/easy-embedded-code Embedded_skill/easy-schematic-design Embedded_skill/easy-pcb-design "$SKILLS/"
```

**One project only:** copy the folders into the project's own skills folder instead.

**Web apps that accept skill uploads:** zip each skill folder separately (the folder itself
at the top of the zip) and upload it in the app's skills settings.

## Try it

The skills turn on by themselves for firmware, schematic and board work. Some prompts to try:

> Write ESP32 code that reads a 4-20 mA pressure sensor and a fire alarm dry contact, and blinks an error code on the LED. My technician must be able to change the limits.

> Here is my STM32 relay controller code. Clean it up and explain it to my team, who are not programmers.

> Draw the state machine for this pump controller and add it to the docs.

> My ESP32 board resets every few hours on site but works fine on my desk. Help me find why.

> Put my STM32CubeIDE project on GitHub properly. There is a WiFi password in main.c.

> MicroPython on a Raspberry Pi Pico: count pulses from a water flow meter and show litres per minute. Keep it simple for my team.

> Design the input circuit for a 24 V dry contact from a fire panel, 50 m cable, into a 3.3 V microcontroller. Show the calculations.

> Review my schematic PDF against the standards and list what to fix before layout.

> Plan a KiCad board for a 24 V pump monitor: 4 opto inputs, 2 relays, two 4-20 mA inputs, isolated RS-485 and a 4G modem.

> How wide should a 3 A relay trace be, and how far must 230 V copper stay from the 5 V side?

> Check my Gerber zip before I order from the factory.

> My new board pulls 500 mA and gets hot as soon as I power it. Help me find the fault.

You can also ask for a skill by name: *"Use the easy-schematic-design skill."*

## Works well with

Each skill is complete on its own, and also works alongside other embedded skills (coding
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

easy-schematic-design/
├── SKILL.md                  10-step schematic workflow, problem solving, final checklist
├── references/
│   ├── standards.md          Symbols, designators, value codes, E-series, units, sheets,
│   │                         title blocks, safety and earth symbols, where to get them
│   ├── drawing-rules.md      Layout, wires, junctions, labels, net names, power symbols,
│   │                         connectors, notes, safety areas, worked example
│   ├── circuit-blocks.md     Formulas and worked examples for 20 common circuits
│   └── review-and-erc.md     ERC, derating, worst case, review checklist, common mistakes,
│                             outputs, layout handover, revisions and git
└── scripts/
    ├── e_series.py           Standard values, IEC 60062 codes, divider and LED resistors
    └── check_schematic.py    Checks KiCad schematics before layout

easy-pcb-design/
├── SKILL.md                  11-step board workflow, problem solving, final checklist
├── references/
│   ├── standards.md          IPC / IEC spacing, trace width, vias, classes, footprint
│   │                         names, EMC tests, file formats, where to get the standards
│   ├── design-rules.md       Power, MCU, I/O, 4-20 mA, relays, buses, 4G / RF, EMC,
│   │                         thermal, mechanical, DFM / DFA / DFT, silkscreen
│   ├── libraries.md          Standard symbol / footprint / 3D sources and how to verify them
│   ├── outputs.md            Gerber X2, drill, BOM, pick-and-place, fab notes, kicad-cli,
│   │                         hardware git layout, revisions
│   └── review-and-bringup.md Review checklists, bring-up plan, common board problems, ECOs
└── scripts/
    ├── trace_width.py        Trace width for a current (IPC-2221 formula)
    └── check_fab_outputs.py  Checks a release folder or zip before ordering
```

## Contributing

Ideas, fixes and new templates are welcome. Open an issue or a pull request and describe the
problem it solves for the person who has to maintain the code.

## License

[MIT](LICENSE): free to use, change and share, including in commercial products. Keep the
licence notice in copies of the skill.
