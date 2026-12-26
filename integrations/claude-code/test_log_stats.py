#!/usr/bin/env python3
"""log_stats against a written log. Stdlib only. Exit 0 = pass.

What it pins: outcomes count whoever recorded them, a partial negative vote
is negative, and a memory shown but never rated is counted however rarely it
was shown.

Usage: test_log_stats.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="rfm-logstats-")
failures = []


def check(name, ok, detail=""):
    print(f"  {'ok' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail
                                                   else ""))
    if not ok:
        failures.append(name)


def report(*recs):
    path = os.path.join(TMP, "log.jsonl")
    with open(path, "w") as f:
        for n, r in enumerate(recs):
            f.write(json.dumps({"t": 1.8e9 + n, **r}) + "\n")
    r = subprocess.run([sys.executable, os.path.join(HERE, "log_stats.py"), path],
                       capture_output=True, text=True)
    return " ".join((r.stdout + r.stderr).split())


def search(*ids):
    return {"op": "search", "results": [{"id": i} for i in ids]}


out = report(search(1), {"op": "outcome_inferred", "id": 1, "outcome": 1.0})
check("an inferred outcome closes the loop", "OPEN LOOP" not in out, out)
out = report(search(1), {"op": "sweep_judge", "id": 1, "outcome": None})
check("a judge that abstained does not", "OPEN LOOP" in out, out)
out = report({"op": "injection", "injected": [1, 2]},
             {"op": "outcome_inferred", "id": 1, "outcome": -1.0})
check("injected memories are memories shown", "(50.0% of shown)" in out, out)
out = report(search(1), {"op": "feedback", "id": 1, "helped": True,
                         "outcome": -0.5})
check("a partial negative vote is negative", "negative : 0 / 1" in out, out)
out = report(search(*range(12)), search(*range(11)),
             {"op": "outcome_inferred", "id": 0, "outcome": 1.0})
check("unrated memories are counted past the top ten",
      "11 memories shown but never given an outcome" in out, out)

print("all passed" if not failures else f"FAILED: {', '.join(failures)}")
sys.exit(1 if failures else 0)
