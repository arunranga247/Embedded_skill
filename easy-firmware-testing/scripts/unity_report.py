#!/usr/bin/env python3
"""
Read Unity test output and report it in plain words (and as JUnit XML for CI).

Unity prints one line per test and a summary per test program:
    test/test_pump.c:25:test_pump_starts_when_fire_active:PASS
    test/test_pump.c:40:test_pump_stays_off_for_short_pulse:FAIL: Expected TRUE Was FALSE
    test/test_crc.c:12:test_crc_empty_buffer:IGNORE: not written yet
    -----------------------
    3 Tests 1 Failures 1 Ignored
    FAIL

Lines can come from a PC run or from a serial log of the board (timestamps and other log
lines around them are fine). The script also notices when the summary is missing: the board
reset, hung or lost power during the tests.

Usage:
    python unity_report.py output.txt [more.txt ...] [--junit report.xml]
    some_test_program | python unity_report.py - --junit report.xml

Exit code: 0 = all passed, 1 = failures or incomplete run, 2 = no Unity output found.
Standard library only.
"""

import argparse
import re
import sys
import xml.etree.ElementTree as ET

RESULT = re.compile(r"(?P<file>[\w./\\:-]*?[\w-]+\.\w+):(?P<line>\d+):(?P<name>\w+):"
                    r"(?P<status>PASS|FAIL|IGNORE)(?::\s*(?P<msg>.*))?\s*$")
SUMMARY = re.compile(r"(?P<tests>\d+)\s+Tests\s+(?P<fail>\d+)\s+Failures\s+(?P<ign>\d+)\s+Ignored")


def parse(lines):
    """Return a list of runs. Each run: {'tests': [...], 'summary': (t, f, i) or None}."""
    runs = []
    current = {"tests": [], "summary": None}
    for raw in lines:
        line = raw.rstrip("\r\n")
        m = RESULT.search(line)
        if m:
            current["tests"].append({
                "file": m.group("file").replace("\\", "/"),
                "line": int(m.group("line")),
                "name": m.group("name"),
                "status": m.group("status"),
                "msg": (m.group("msg") or "").strip(),
            })
            continue
        s = SUMMARY.search(line)
        if s:
            current["summary"] = (int(s.group("tests")), int(s.group("fail")), int(s.group("ign")))
            runs.append(current)
            current = {"tests": [], "summary": None}
    if current["tests"]:
        runs.append(current)              # results without a summary: incomplete run
    return runs


def write_junit(runs, path):
    root = ET.Element("testsuites")
    for i, run in enumerate(runs, 1):
        files = {t["file"] for t in run["tests"]}
        suite_name = files.pop() if len(files) == 1 else f"run{i}"
        suite = ET.SubElement(root, "testsuite", name=suite_name,
                              tests=str(len(run["tests"])),
                              failures=str(sum(t["status"] == "FAIL" for t in run["tests"])),
                              skipped=str(sum(t["status"] == "IGNORE" for t in run["tests"])))
        for t in run["tests"]:
            case = ET.SubElement(suite, "testcase", name=t["name"], classname=t["file"],
                                 file=t["file"], line=str(t["line"]))
            if t["status"] == "FAIL":
                ET.SubElement(case, "failure", message=t["msg"] or "failed").text = f"{t['file']}:{t['line']}: {t['msg']}"
            elif t["status"] == "IGNORE":
                ET.SubElement(case, "skipped", message=t["msg"] or "ignored")
        if run["summary"] is None:
            case = ET.SubElement(suite, "testcase", name="run_completed", classname=suite_name)
            ET.SubElement(case, "error", message="No Unity summary line: the run stopped early (reset, hang or power loss?)")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main():
    p = argparse.ArgumentParser(description="Summarise Unity test output; optional JUnit XML.")
    p.add_argument("files", nargs="+", help="Unity output files, or - for standard input")
    p.add_argument("--junit", help="write JUnit XML to this file (for CI test reports)")
    a = p.parse_args()

    lines = []
    for f in a.files:
        if f == "-":
            lines += sys.stdin.readlines()
        else:
            with open(f, encoding="utf-8", errors="replace") as fh:
                lines += fh.readlines()

    runs = parse(lines)
    tests = [t for r in runs for t in r["tests"]]
    if not tests:
        print("No Unity test results found in the input.")
        return 2

    passed = sum(t["status"] == "PASS" for t in tests)
    failed = [t for t in tests if t["status"] == "FAIL"]
    ignored = [t for t in tests if t["status"] == "IGNORE"]
    problems = []

    for i, r in enumerate(runs, 1):
        if r["summary"] is None:
            last = r["tests"][-1]
            problems.append(f"run {i} has no summary line: it stopped after {last['name']} "
                            f"({last['file']}:{last['line']}) - the board may have reset, hung or lost power")
        else:
            t, f, ig = r["summary"]
            got_f = sum(x["status"] == "FAIL" for x in r["tests"])
            if t != len(r["tests"]) or f != got_f:
                problems.append(f"run {i}: summary says {t} tests / {f} failures but {len(r['tests'])} "
                                f"result lines / {got_f} failures were found (lost serial data?)")

    print(f"Unity results: {len(tests)} tests in {len(runs)} run(s)")
    print(f"  Passed : {passed}")
    print(f"  Failed : {len(failed)}")
    print(f"  Ignored: {len(ignored)}")
    if failed:
        print("\nFailures:")
        for t in failed:
            print(f"  {t['file']}:{t['line']}  {t['name']}\n      {t['msg'] or '(no message)'}")
    if ignored:
        print("\nIgnored (not run - each needs a reason and a plan):")
        for t in ignored:
            print(f"  {t['name']}: {t['msg'] or '(no reason given)'}")
    if problems:
        print("\nProblems with the run:")
        for msg in problems:
            print("  " + msg)

    if a.junit:
        write_junit(runs, a.junit)
        print(f"\nJUnit XML written to {a.junit}")

    ok = not failed and not problems
    print("\nResult: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
