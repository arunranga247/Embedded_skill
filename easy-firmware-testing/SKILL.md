---
name: easy-firmware-testing
description: Plan, write, run and report firmware tests the way experienced embedded test engineers do, following published standards (ISO/IEC/IEEE 29119 test design and documentation, IEC 61508 / ISO 26262 / IEC 62304 / DO-178C verification and coverage, IEC 60730-1 Class B self-tests, MISRA C static analysis). Covers testable firmware design, host unit tests (Unity, Ceedling, CMock, GoogleTest, pytest for MicroPython), fakes for hardware and time, on-target and hardware-in-the-loop tests with Python, fault injection, power and soak tests, production tests, static analysis, coverage, CI pipelines, requirement traceability and test reports. Everything is explained simply so beginners and technicians can run and maintain the tests. Use this skill whenever the user mentions testing firmware or embedded code, unit tests, test cases, test plan, Unity, Ceedling, CMock, GoogleTest, pytest on a device, mocks or fakes for a HAL, HIL / hardware-in-the-loop, test rig or fixture, regression, code coverage, static analysis, MISRA, cppcheck, CI for firmware, a bug that keeps coming back, or proving that a device works before release, even if they do not say "testing".
---

# Easy Firmware Testing

A device that works on the desk can still fail on site: a sensor wire breaks, the supply dips,
the network drops for a day, a timer wraps after 49 days. Testing finds these before a customer
does, and keeps fixed bugs fixed. This skill builds tests that are **simple to read, quick to run,
and trusted** by the whole team.

Goals, in order:

1. **Safety functions proved.** Everything that protects people or equipment (alarms, pump
   start, trips, interlocks) has tests for normal, boundary and fault cases.
2. **Bugs found early and cheaply.** Most logic is tested on a PC in seconds, without hardware.
3. **Every requirement has a test, every test has a reason.** Requirement IDs link the two, so
   anyone can see what is proved and what is not.
4. **Repeatable.** One command runs the tests; the same tests run on every change (CI).
5. **Readable by non-experts.** Test names say what is checked; reports say pass or fail in plain
   words; a technician can run the hardware tests from a checklist.

Write all tests, documents, reports and commit messages as the user's own engineering work:
no assistant, AI or tool names in the deliverables.

## Which reference to read

| Task | Read |
|---|---|
| Which standard asks for which tests, coverage levels, Class B self-tests, test design techniques | `references/standards.md` |
| Designing code for testing, host unit tests in C (Unity, Ceedling, CMake) and Python (pytest), fakes, time, state machines, coverage | `references/unit-testing.md` |
| Tests on the real board, test commands, hardware-in-the-loop rigs with Python, fault injection, power, soak, OTA and production tests | `references/target-and-hil.md` |
| Static analysis, compiler warnings, CI pipeline, test plan / case / report templates, traceability, flaky tests, bug reports | `references/ci-and-reports.md` |

Scripts (Python 3, no extra packages):

- `scripts/unity_report.py` - reads Unity test output (from a PC run or a serial log of the board),
  prints a plain summary, lists failures, writes JUnit XML for CI, and detects a board that reset
  in the middle of the tests.
- `scripts/trace_matrix.py` - builds the requirement-to-test traceability matrix from
  requirement IDs (`REQ-012`) in documents and tests, adds pass / fail from results, and lists
  requirements with no test.

---

## Workflow

For a new project follow all steps. For a bug fix: write the failing test first (step 4 or 5),
fix, then run the full suite (step 8).

### Step 1: Make the firmware testable

Tests are only easy when the code allows them. Check (and propose fixes for) these, detailed in
`references/unit-testing.md`:

- Logic (decisions, state machines, calculations, parsers) is separate from hardware access
  (registers, HAL calls), behind small interface functions that a test can replace with a fake.
- Time comes from one function (`time_now_ms()`) so tests can control it.
- Interrupt handlers only capture data; the processing is a normal function a test can call.
- Settings and limits are in one file, so tests use the same values as the product.

### Step 2: Requirements with IDs and a test plan

- Give every requirement an ID and a testable sentence with numbers:
  `REQ-004: When the fire input is active for 500 ms or more, the main pump starts within 2 s.`
- Write `docs/test_plan.md` (template in `references/ci-and-reports.md`): what is tested at which
  level, tools, rig, pass criteria, who runs what, when.
- Mark safety-related requirements (`SAFETY`); they get boundary and fault tests at every level.

### Step 3: Static checks first

Compiler warnings as errors, a static analyser (cppcheck / clang-tidy, MISRA checker where
required), stack and size reports. They find whole classes of bugs without writing a test.
Commands in `references/ci-and-reports.md`.

### Step 4: Unit tests on the PC

For each module: normal cases, boundary values, invalid inputs, every state machine transition,
time wrap-around, and error paths. Use test design techniques (equivalence classes, boundary
values, decision tables, state transitions) from `references/standards.md` section 6.

Name tests as sentences: `test_pump_starts_when_pressure_below_limit_for_2s`. Put the requirement
ID in a comment above the test: `// Verifies: REQ-004`.

### Step 5: Tests on the board and hardware-in-the-loop

Run what only real hardware can prove: drivers, timing, interrupts, peripherals, power, the whole
device against simulated field signals. A Python test runner drives the board over UART and a
rig switches inputs and measures outputs. Templates in `references/target-and-hil.md`.

### Step 6: Fault, power and long-run tests

Break things on purpose and check the device fails safe and recovers: sensor wire cut, short,
communication loss, corrupted settings, supply dips and brown-outs, power cut during a flash
write, watchdog, network gone for a day, a 49-day timer wrap (simulated). Then a soak test (days,
not minutes). Lists in `references/target-and-hil.md`.

### Step 7: Coverage and traceability

- Measure coverage of host tests (gcov / gcovr / lcov). Look at the **uncovered lines**: each is
  either a missing test or dead code. Targets depend on risk (`references/standards.md` section 3).
- Run `python scripts/trace_matrix.py --req docs/requirements.md --tests test/` and close every
  requirement with no test.

### Step 8: Automate (CI)

Every push: build all targets, static analysis, host unit tests, coverage report, size report.
Hardware tests on a schedule or before release on a bench runner. Workflow template in
`references/ci-and-reports.md`.

### Step 9: Production test

A short, automatic test for every manufactured board: power rails, programming, each input and
output, communication, calibration, serial number and result stored. Template in
`references/target-and-hil.md`.

### Step 10: Report

A test report per release: version tested, what passed, what failed with bug numbers, what was
not tested and why, and the traceability matrix. Template in `references/ci-and-reports.md`.
Commit / tag / push only when the user asks.

---

## When a test fails

1. **Read the failure exactly**: which test, which line, expected vs actual.
2. **Decide: product bug, test bug, or rig / environment problem.** Re-run once; if it passes,
   treat it as a flaky test to investigate, not as "fixed".
3. **Reproduce in the smallest place**: a host unit test if possible.
4. **Fix the cause**, keep the test (it now guards against the bug returning), and add a test for
   similar cases.
5. Record it: bug report with Problem, Cause, Fix, Test that proves it (template in
   `references/ci-and-reports.md`).

Never delete or weaken a failing test to make the suite green. If a test is wrong, fix it and say
why in the commit message.

## Explaining tests to a non-expert

- A unit test is like checking each part of a pump on the bench before installing it; a system
  test is the commissioning test of the whole pump room.
- Show the report's first lines: how many tests, how many passed, what failed in plain words.
- Show the traceability matrix as "what the device promises" next to "how we proved it".
- For technicians: the hardware test checklist with expected readings, and what to do when a step fails.

## Final checklist

- [ ] Logic separated from hardware; time, I/O and storage behind fakeable functions.
- [ ] Requirements have IDs and numbers; safety requirements marked; test plan written.
- [ ] Warnings as errors; static analysis clean or each finding justified.
- [ ] Unit tests: normal, boundary, invalid, every state transition, time wrap, error paths.
- [ ] Board / HIL tests for drivers, timing, I/O, communication, power.
- [ ] Fault injection, power-cut, watchdog and soak tests done for field devices.
- [ ] Coverage measured; uncovered lines explained; traceability matrix has no untested requirement.
- [ ] One command runs the tests; CI runs them on every push.
- [ ] Production test defined for manufactured boards.
- [ ] Test report for the release; no failing test deleted or weakened; no AI names in any file.
