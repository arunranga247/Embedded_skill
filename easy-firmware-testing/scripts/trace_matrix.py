#!/usr/bin/env python3
"""
Build a requirement-to-test traceability matrix.

1. Reads requirement IDs (default pattern REQ-<number>) from requirement documents.
   A requirement is a line that starts with its ID (after list marks, table pipes or '#'):
       REQ-004 [SAFETY] When the fire input is active for 500 ms, the pump starts within 2 s.
       | REQ-005 | A fire pulse shorter than 500 ms is ignored. |
2. Finds tests that mention the IDs: C / C++ (Unity `void test_x(void)`, GoogleTest `TEST(A, B)`)
   and Python (`def test_x(...)`). An ID in the comment just above a test, on the same line,
   or inside the test body links it to that test:
       /* Verifies: REQ-004 */
       void test_pump_starts_when_fire_active(void) { ... }
3. Optionally reads results (JUnit XML from pytest / CI, or Unity text output) to add
   PASS / FAIL per requirement.

Usage:
    python trace_matrix.py --req docs/requirements.md --tests test/ hil/
    python trace_matrix.py --req docs/requirements.md --tests test/ \
        --results build/unit.xml build/unity.txt --out docs/traceability.md --strict

--strict: exit code 1 if any requirement has no test, any linked test failed, or a test
mentions an unknown ID. Standard library only.
"""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unity_report import parse as parse_unity  # noqa: E402  (same folder)

TEST_EXT = (".c", ".cc", ".cpp", ".h", ".hpp", ".py")
C_TEST = re.compile(r"^\s*(?:static\s+)?void\s+(test\w*)\s*\(")
GTEST = re.compile(r"^\s*TEST(?:_F|_P)?\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)")
PY_TEST = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(")
COMMENT_OR_DECORATOR = re.compile(r"^\s*(//|/\*|\*|#|@)")


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read().splitlines()


def read_requirements(paths, id_re):
    reqs = {}
    start = re.compile(r"^\s*(?:[-*+]\s+|\|\s*|#+\s*|\d+[.)]\s+)?\**(" + id_re.pattern + r")\b\**\s*[|:.-]?\s*(.*)$")
    for path in paths:
        for line in read_lines(path):
            m = start.match(line)
            if m and m.group(1) not in reqs:
                text = m.group(2).strip().strip("|").strip()
                safety = "[SAFETY]" in text.upper()
                text = re.sub(r"\[SAFETY\]\s*", "", text, flags=re.I)
                reqs[m.group(1)] = {"text": text, "safety": safety}
    return reqs


def test_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        else:
            for root, _d, names in os.walk(p):
                for n in sorted(names):
                    if n.endswith(TEST_EXT):
                        yield os.path.join(root, n)


def find_tests(path, id_re):
    """Return {test_name: set(ids)} and the set of IDs mentioned outside any test."""
    lines = read_lines(path)
    defs = []
    for i, line in enumerate(lines):
        m = C_TEST.match(line) or PY_TEST.match(line)
        if m:
            defs.append((i, m.group(1)))
            continue
        g = GTEST.match(line)
        if g:
            defs.append((i, f"{g.group(1)}.{g.group(2)}"))
    # Each test owns the comment / decorator lines right above it, its own line and its body.
    starts = []
    for i, _name in defs:
        j = i
        while j > 0 and COMMENT_OR_DECORATOR.match(lines[j - 1]):
            j -= 1
        starts.append(j)
    tests = {}
    for k, (i, name) in enumerate(defs):
        end = starts[k + 1] if k + 1 < len(defs) else len(lines)
        region = "\n".join(lines[starts[k]:end])
        tests[name] = set(id_re.findall(region))
    head = "\n".join(lines[:starts[0]]) if defs else "\n".join(lines)
    return tests, set(id_re.findall(head))


def read_results(paths):
    """Return {test_name: 'PASS' | 'FAIL' | 'SKIP'} from JUnit XML or Unity text files."""
    results = {}

    def put(name, status):
        # A test that fails anywhere stays FAIL.
        if results.get(name) != "FAIL":
            results[name] = status

    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        if text.lstrip().startswith("<"):
            root = ET.fromstring(text)
            for case in root.iter("testcase"):
                name = re.sub(r"\[.*\]$", "", case.get("name", ""))      # pytest parameters
                status = "PASS"
                if case.find("failure") is not None or case.find("error") is not None:
                    status = "FAIL"
                elif case.find("skipped") is not None:
                    status = "SKIP"
                put(name, status)
                cls = case.get("classname", "")
                if cls:
                    put(f"{cls.split('.')[-1]}.{name}", status)        # GoogleTest Suite.Name
        else:
            for run in parse_unity(text.splitlines()):
                for t in run["tests"]:
                    put(t["name"], {"PASS": "PASS", "FAIL": "FAIL", "IGNORE": "SKIP"}[t["status"]])
    return results


def status_of(tests, results, have_results):
    if not tests:
        return "NOT TESTED"
    if not have_results:
        return "TESTED (not run)"
    states = [results.get(t, "NOT RUN") for t in tests]
    if "FAIL" in states:
        return "FAIL"
    if all(s == "PASS" for s in states):
        return "PASS"
    if "PASS" in states:
        return "PARTLY RUN"
    return "NOT RUN"


def main():
    p = argparse.ArgumentParser(description="Requirement-to-test traceability matrix.")
    p.add_argument("--req", nargs="+", required=True, help="requirement documents (.md, .txt)")
    p.add_argument("--tests", nargs="+", required=True, help="test files or folders")
    p.add_argument("--results", nargs="*", default=[], help="JUnit XML or Unity output files")
    p.add_argument("--pattern", default=r"REQ-\d+", help=r"requirement ID pattern (default REQ-\d+)")
    p.add_argument("--out", help="write the matrix (Markdown) to this file")
    p.add_argument("--strict", action="store_true", help="exit 1 on untested / failed / unknown requirements")
    a = p.parse_args()

    id_re = re.compile(r"\b" + a.pattern + r"\b")
    reqs = read_requirements(a.req, re.compile(a.pattern))
    if not reqs:
        print(f"No requirement IDs matching {a.pattern} found at the start of lines in: {', '.join(a.req)}")
        return 2

    linked = {r: [] for r in reqs}
    unknown = {}
    for path in test_files(a.tests):
        tests, file_ids = find_tests(path, id_re)
        rel = os.path.basename(path)
        for name, ids in tests.items():
            for i in ids:
                (linked[i] if i in linked else unknown.setdefault(i, [])).append(name)
        for i in file_ids:
            target = linked[i] if i in linked else unknown.setdefault(i, [])
            target.append(f"(also mentioned in the header of {rel})")

    results = read_results(a.results) if a.results else {}
    have_results = bool(a.results)

    rows = ["| Requirement | Description | Tests | Result |", "|---|---|---|---|"]
    counts = {}
    for rid in sorted(reqs, key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", r)]):
        tests = [t for t in dict.fromkeys(linked[rid]) if not t.startswith("(also mentioned")]
        notes = [t for t in linked[rid] if t.startswith("(also mentioned")]
        st = status_of(tests, results, have_results)
        counts[st] = counts.get(st, 0) + 1
        label = f"{rid} [SAFETY]" if reqs[rid]["safety"] else rid
        desc = reqs[rid]["text"].replace("|", "/")
        desc = desc if len(desc) <= 90 else desc[:87].rstrip() + "..."
        shown = ", ".join(tests) if tests else "-"
        if notes:
            shown += " " + " ".join(notes)
        mark = f"**{st}**" if st in ("NOT TESTED", "FAIL") else st
        rows.append(f"| {label} | {desc} | {shown} | {mark} |")

    summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
    lines = ["# Traceability matrix", "", f"{len(reqs)} requirements: {summary}", ""] + rows
    if unknown:
        lines += ["", "## IDs used in tests but not found in the requirements", ""]
        lines += [f"- {i}: {', '.join(dict.fromkeys(t))}" for i, t in sorted(unknown.items())]
    text = "\n".join(lines) + "\n"

    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"Matrix written to {a.out}")
    print(text)

    bad = counts.get("NOT TESTED", 0) + counts.get("FAIL", 0) + len(unknown)
    if a.strict and bad:
        print(f"STRICT: {bad} problem(s) - every requirement needs a passing test.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
