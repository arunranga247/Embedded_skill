# Static analysis, CI, test documents and traceability

Contents
1. Compiler warnings
2. Static analysers
3. Stack and size checks
4. CI pipeline (GitHub Actions template)
5. Requirement IDs
6. Test plan template
7. Test case template
8. Traceability matrix
9. Test report template
10. Bug report template
11. Flaky tests
12. Release gate

---

## 1. Compiler warnings

The cheapest static analysis. GCC / Clang flags for firmware and host tests:

```
-Wall -Wextra -Werror -Wshadow -Wconversion -Wsign-conversion -Wdouble-promotion
-Wformat=2 -Wundef -Wcast-align -Wstrict-prototypes -Wmissing-prototypes -Wswitch-enum
```

- Turn them on at the start of a project; on an old project, turn on one at a time and fix.
- Never silence a warning with a cast without a comment saying why it is safe.
- Build with two compilers if possible (the target GCC and host Clang): each finds different bugs.

## 2. Static analysers

```
cppcheck --enable=warning,style,performance,portability --std=c11 \
         --inline-suppr --error-exitcode=1 -I src src/

clang-tidy src/app/*.c -- -Isrc/app -Isrc/iface
```

- MISRA C: a qualified MISRA checker for certified products; `cppcheck --addon=misra` checks a
  subset and is a good start for others.
- Each suppression has a comment with the reason (`// cppcheck-suppress knownConditionTrueFalse
  -- WHY: value set by DMA`).
- Keep a short list of accepted deviations in `docs/static_analysis.md` (rule, place, reason,
  reviewer).

## 3. Stack and size checks

- `-fstack-usage` makes the compiler write a `.su` file per source file with each function's stack
  use; add the deepest call chain per task and compare with the task's stack size (keep 25-50 %
  margin). Check at run time too: stack high-water marks (FreeRTOS
  `uxTaskGetStackHighWaterMark()`) reported in the soak test.
- `arm-none-eabi-size firmware.elf` after every build; CI fails if flash or RAM use exceeds a
  limit (for example 85 %), so growth is seen early.
- Map file (`-Wl,-Map=firmware.map`) to find what uses the space.

## 4. CI pipeline (GitHub Actions template)

```yaml
# .github/workflows/firmware.yml
name: firmware
on: [push, pull_request]

jobs:
  test-and-build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install tools
        run: sudo apt-get update && sudo apt-get install -y cmake cppcheck gcovr gcc-arm-none-eabi

      - name: Static analysis
        run: cppcheck --enable=warning,style,performance,portability --std=c11 --inline-suppr --error-exitcode=1 -I src src/

      - name: Unit tests (host)
        run: |
          cmake -S test -B build/test
          cmake --build build/test
          ctest --test-dir build/test --output-on-failure

      - name: Coverage
        run: gcovr -r . --filter src/ --print-summary --html-details -o build/coverage.html

      - name: Firmware build and size
        run: |
          cmake -S . -B build/fw -DCMAKE_TOOLCHAIN_FILE=cmake/arm-gcc.cmake
          cmake --build build/fw
          arm-none-eabi-size build/fw/firmware.elf

      - name: Keep reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: reports
          path: |
            build/coverage.html
            build/fw/firmware.elf
            build/fw/firmware.map
```

- Adjust the paths and the toolchain file to the project; ESP-IDF, PlatformIO and Zephyr have
  their own build commands (`idf.py build`, `pio test -e native`, `west build` / `twister`).
- Hardware-in-the-loop tests: a self-hosted runner on the test bench PC, triggered nightly or
  before a release (`runs-on: [self-hosted, hil-bench]`).
- Branch protection: merging needs a green pipeline.

## 5. Requirement IDs

```
REQ-004  [SAFETY]  When the fire input is active for 500 ms or more, the main pump starts within 2 s.
REQ-005            A fire input pulse shorter than 500 ms is ignored.
REQ-012            A 4-20 mA signal of 3.6 mA or less raises SENSOR FAULT within 5 s.
```

- ID format `REQ-` + number, never re-used; deleted requirements stay listed as "deleted".
- Each requirement is testable: a measurable condition, a limit and a time.
- Tests mention the IDs they verify (`// Verifies: REQ-004` in C, `# Verifies: REQ-004` in Python).

## 6. Test plan template

Based on the content of ISO/IEC/IEEE 29119-3, shortened for small teams. `docs/test_plan.md`:

```
# Test plan: <product> firmware <version>

1. Scope: what is tested (modules, features), what is not and why.
2. References: requirements document and version, standards that apply.
3. Risks and integrity: safety-related functions (list), required coverage.
4. Test levels:
   | Level            | What                         | Tools               | Who / when            |
   | Static analysis  | All code                     | GCC warnings, cppcheck | CI, every push     |
   | Unit (host)      | app/ modules                 | Unity, CMake, gcovr | CI, every push        |
   | Target / HIL     | Drivers, I/O, requirements   | pytest, rig v2      | Nightly, before release |
   | System / soak    | Whole device 72 h            | Rig, log script     | Before release        |
   | Production       | Every board                  | Fixture v1          | Factory               |
5. Test environment: rig description, firmware build used, instruments and calibration dates.
6. Pass criteria: all tests pass; coverage targets met; no open critical bugs; soak passed.
7. Deliverables: test report, traceability matrix, coverage report, bug list.
```

## 7. Test case template

For tests that are not obvious from their code (system, HIL, manual):

```
ID:            TC-HIL-004
Verifies:      REQ-004
Purpose:       Fire input starts the main pump within 2 s.
Setup:         Rig v2, supply 24 V, device in AUTO, pump output connected to rig input DI3.
Steps:         1. Switch FIRE input on.  2. Measure time until DI3 closes.
Expected:      DI3 closes in 2.0 s or less.
Boundary:      Repeat at 18 V and 30 V supply.
Automated by:  hil/test_pump.py::test_fire_input_starts_pump_within_2s
```

## 8. Traceability matrix

Shows every requirement with the tests that verify it and their result:

| Requirement | Tests | Result |
|---|---|---|
| REQ-004 [SAFETY] | test_pump_starts_when_fire_input_active_for_500ms, test_fire_input_starts_pump_within_2s | PASS |
| REQ-005 | test_short_fire_pulse_is_ignored | PASS |
| REQ-012 | - | **NOT TESTED** |

Generate it instead of writing it by hand:

```
python scripts/trace_matrix.py --req docs/requirements.md --tests test/ hil/ \
       --results build/unit.xml build/hil.xml --out docs/traceability.md --strict
```

`--strict` exits with an error while any requirement has no test or a failing test: put it in CI.

## 9. Test report template

`docs/test_report_<version>.md`:

```
# Test report: <product> firmware <version> (<git commit>)

Date: 2026-12-04        Tested by: <initials>        Approved by: <initials>

## Summary
Result: PASS / FAIL
Unit tests: 214 / 214 passed     Coverage: 91 % statements, 86 % branches (safety modules 100 %)
HIL tests: 38 / 39 passed (1 failure: BUG-057)      Soak: 72 h, no reset, memory stable
Static analysis: 0 open findings (3 justified deviations, see docs/static_analysis.md)

## Failures and open bugs
| Bug | Test | Effect | Decision |
| BUG-057 | test_modbus_max_rate | 1 timeout per 10 000 frames at 115200 baud | Release allowed, fix in 1.4.3 |

## Not tested
| What | Why | Risk |

## Environment
Rig v2, firmware build <hash>, instruments: <list with calibration dates>

## Traceability
See docs/traceability.md (generated from this run).
```

## 10. Bug report template

```
ID:          BUG-057
Title:       Modbus slave misses 1 in 10 000 requests at 115200 baud
Version:     1.4.2 (a1b2c3d)        Found by test: hil/test_modbus.py::test_modbus_max_rate
Steps:       1. ...  2. ...
Expected:    Reply to every request within 50 ms.
Actual:      Timeout about once per 10 000 frames; UART overrun flag set.
Evidence:    Log file, logic analyser capture.
Severity:    Major / Minor / Critical (safety)
Cause:       (filled when known)
Fix:         (commit)
Test added:  (test name that now guards it)
```

## 11. Flaky tests

A test that sometimes passes and sometimes fails is a bug in the product, the test or the rig,
until proved otherwise. Do not just re-run it until green.

| Common cause | Fix |
|---|---|
| Fixed `sleep()` waiting for the device | Poll with a timeout (`wait_for()`), measure real timing |
| Tests depend on order or leftover state | Reset everything in `setUp()` / the rig fixture |
| Serial buffer holds old replies | Clear the input buffer before each command |
| Real race condition in firmware | Reproduce with many repetitions; this is a product bug |
| Rig contact bounce, loose wires | Fix the rig; add a rig self-test |

Repeat a suspicious test many times (`pytest --count=200` with the pytest-repeat plugin, or a
loop) and record the failure rate before and after the fix.

## 12. Release gate

A release is allowed only when:

- [ ] CI green on the release commit (build, static analysis, unit tests, size limits).
- [ ] HIL suite passed on the release build; soak test passed.
- [ ] Coverage targets met; uncovered lines explained.
- [ ] Traceability matrix: no requirement untested; all safety requirements PASS.
- [ ] Open bugs reviewed; none critical; decisions written in the report.
- [ ] Test report written and approved; firmware version and git tag match the tested build.
