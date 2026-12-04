# Testing standards: what they ask for and how to apply them

Standards turn "we tested it" into something a customer, auditor or new engineer can check.
Even when no standard is required, using their methods gives better tests for little extra work.
Confirm details against the current edition when a product must comply.

Contents
1. Which standard covers what
2. Integrity levels: how much testing is enough
3. Code coverage levels
4. IEC 60730-1 Class B self-tests (appliances and controls)
5. Coding standards checked by static analysis
6. Test design techniques (ISO/IEC/IEEE 29119-4)
7. Environmental and EMC tests (system level)
8. Where to get the documents

---

## 1. Which standard covers what

| Standard | Field | What it asks for in testing |
|---|---|---|
| ISO/IEC/IEEE 29119 (parts 1-5) | Any software | Test process, test documentation (part 3), test design techniques (part 4) |
| IEEE 1012 | Any system / software | Verification and validation activities by integrity level |
| IEC 61508-3 | Functional safety, industrial (SIL 1-4) | Recommended verification techniques per SIL (tables in annexes A and B): static analysis, boundary values, coverage, fault insertion, traceability |
| ISO 26262-6 | Road vehicles (ASIL A-D) | Unit and integration verification methods, structural coverage per ASIL, requirements-based tests, fault injection |
| IEC 62304 | Medical device software (class A, B, C) | Unit verification, integration and system testing, documented per safety class |
| DO-178C | Airborne software (levels A-E) | Requirements-based tests, structural coverage per level, independence |
| IEC 60730-1 annex H | Automatic electrical controls (appliances, burners, valves) | Class B / C software: self-tests of CPU, memory, clock, I/O during operation |
| IEC 60335-1 | Household appliances | Refers to IEC 60730-1 for software protecting against hazards |
| EN 54 series | Fire detection and alarm systems | Product tests for fire alarm equipment (follow the part for the product type) |
| MISRA C:2012 / C:2023, MISRA C++:2023 | Safety-related C / C++ | Coding rules checked by static analysis |
| SEI CERT C | Secure C | Rules against undefined behaviour and security bugs |
| IEC 60068-2 | Environmental testing | Temperature, humidity, vibration, shock test methods |
| IEC 61000-4-x | EMC immunity | ESD, bursts, surge, conducted RF: system tests the firmware must survive |

## 2. Integrity levels: how much testing is enough

Safety standards scale the testing with the harm a failure can cause:

| Harm if the software fails | IEC 61508 | ISO 26262 | IEC 62304 | DO-178C |
|---|---|---|---|---|
| None / inconvenience | - (no SIL) | QM | Class A | Level E / D |
| Minor injury or damage | SIL 1 | ASIL A-B | Class B | Level C |
| Serious injury | SIL 2-3 | ASIL C | Class C | Level B |
| Death, many people at risk | SIL 3-4 | ASIL D | Class C | Level A |

The table is a rough guide for planning; the level of a real product comes from its hazard and
risk analysis. Practical rule even without certification: decide which functions are
**safety-related** (fire pump start, alarm, trip, interlock), mark their requirements, and give
those functions the stricter column: more test cases, higher coverage, fault injection, review
by a second person.

## 3. Code coverage levels

| Coverage | Meaning | Required (examples) |
|---|---|---|
| Statement | Every line ran at least once | DO-178C level C; good minimum for any product |
| Branch / decision | Every `if` went both ways, every `case` ran | DO-178C level B; ISO 26262 ASIL B-C recommended |
| MC/DC (modified condition / decision coverage) | Each condition in a decision shown to change the result on its own | DO-178C level A; ISO 26262 ASIL D highly recommended |

Practical targets for non-certified products: **100 % of safety-related modules' branches**,
80 % or more statements overall, and every uncovered line explained (dead code removed, or a
missing test added). Coverage shows what was **not** tested; high coverage alone does not prove
the tests check the right results.

MC/DC example for `if (pressure_low && (manual || auto_mode))`:

| Test | pressure_low | manual | auto_mode | Result | Shows the effect of |
|---|---|---|---|---|---|
| 1 | T | T | F | T | |
| 2 | F | T | F | F | pressure_low (vs 1) |
| 3 | T | F | F | F | manual (vs 1) |
| 4 | T | F | T | T | auto_mode (vs 3) |

## 4. IEC 60730-1 Class B self-tests (appliances and controls)

Class B software (preventing unsafe operation of the appliance) must detect faults of the
microcontroller itself, at start-up and periodically while running. Typical tests:

| Component | Typical self-test |
|---|---|
| CPU registers | Write and read patterns to registers (start-up and periodic) |
| Program counter / flow | Program flow monitoring; independent watchdog |
| Interrupts | Check each interrupt occurs at the expected rate (not too often, not missing) |
| Clock | Compare the main clock against an independent source (LSI, mains frequency, RTC) |
| Invariable memory (flash) | CRC of the program image compared with a stored value |
| Variable memory (RAM) | March test (e.g. March C) on start-up; periodic tests on parts of RAM |
| Internal data path / addressing | Covered by memory tests with address patterns |
| External communication | CRC / checksum and timeout on every message |
| I/O | Plausibility checks (read back outputs, compare redundant inputs, ADC reference) |

MCU vendors publish certified self-test libraries (for example ST's X-CUBE-CLASSB and Microchip's
Class B safety software library); using one saves months. Each self-test needs its own test that
**injects the fault** (corrupt a flash byte in a test build, stop the clock source) and checks the
device reaches the safe state.

## 5. Coding standards checked by static analysis

- **MISRA C:2012 / C:2023**: rules (required / advisory / mandatory) for safe C. Deviations are
  allowed only with a written, reviewed justification. Checked with a MISRA checker (commercial
  tools, or the cppcheck MISRA add-on for a subset).
- **CERT C**: rules against undefined behaviour and security problems (buffer overflows, integer
  overflow, format strings).
- **Compiler warnings** are the cheapest static analysis: `-Wall -Wextra -Werror` and more
  (`references/ci-and-reports.md`).

## 6. Test design techniques (ISO/IEC/IEEE 29119-4)

| Technique | How | Firmware example |
|---|---|---|
| Equivalence partitioning | Split inputs into groups that behave the same; test one from each | Pressure: below low limit / normal / above high limit / sensor fault |
| Boundary value analysis | Test at, just below and just above each limit | Low limit 2.0 bar: test 1.9, 2.0, 2.1; 4-20 mA fault at 3.6 mA: test 3.5, 3.6, 3.7 |
| Decision table | List every combination of conditions and the expected action | Auto/manual x fire input x pressure -> pump command |
| State transition | Test every transition, and that invalid events are ignored in each state | Pump IDLE -> STARTING -> RUNNING -> FAULT; "stop" while STARTING |
| Error guessing | Use experience of what usually breaks | Timer wrap, empty buffer, full buffer, power cut during write |
| Requirements-based | At least one test per requirement, traced by ID | `// Verifies: REQ-004` |
| Random / fuzz | Many random or malformed inputs | Modbus parser with random frames must never crash |

## 7. Environmental and EMC tests (system level)

The firmware must keep working (or recover safely) during:
- Temperature extremes and changes (IEC 60068-2-1 cold, -2-2 dry heat, -2-14 change, -2-78 damp heat).
- ESD, fast transients, surge (IEC 61000-4-2, -4-4, -4-5): check for resets, frozen
  communication, wrong outputs, corrupted settings, and that it recovers without a technician.
- Supply dips and interruptions (IEC 61000-4-11 for AC mains, IEC 61000-4-29 for DC ports).

Record the firmware version used in every lab test.

## 8. Where to get the documents

- ISO/IEC/IEEE 29119, ISO 26262: iso.org (paid). IEEE 1012: IEEE standards store.
- IEC 61508, IEC 62304, IEC 60730, IEC 60068, IEC 61000: webstore.iec.ch (paid); in India, BIS
  adopts many as IS/IEC.
- DO-178C: rtca.org. MISRA: misra.org.uk (the C guidelines are sold at low cost). CERT C:
  wiki.sei.cmu.edu (free).
- Vendor Class B libraries and application notes: the MCU vendor's website.
