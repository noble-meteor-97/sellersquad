#!/usr/bin/env python3
"""Run SellerSquad end-to-end on the fixture inbox.

Usage: python3 run_demo.py
Writes output/audit.jsonl, output/results.json, output/dashboard.html
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sellersquad.audit import AuditLog
from sellersquad.dashboard import build_dashboard
from sellersquad.engine import SquadEngine

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")


def load(name):
    with open(os.path.join(BASE, "data", name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    os.makedirs(OUT, exist_ok=True)
    kill_path = os.path.join(OUT, "KILL_SWITCH")
    if os.path.exists(kill_path):
        os.remove(kill_path)  # a fresh demo run starts with the switch off
    audit = AuditLog(os.path.join(OUT, "audit.jsonl"))
    engine = SquadEngine(load("inbox_fixture.json"), load("stock_sheet.json"),
                         audit, kill_path, max_actions=100)
    run = engine.run()
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(run, fh, indent=2, ensure_ascii=False)
    build_dashboard(run, audit.read_all(), os.path.join(OUT, "dashboard.html"))

    counts = {}
    for r in run["results"]:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    print(f"Processed {run['processed']} messages · halted={run['halted']} "
          f"({run['halt_reason']}) · budget {run['actions_used']}/{run['max_actions']}")
    for outcome, n in sorted(counts.items()):
        print(f"  {outcome}: {n}")
    print("Outputs: output/audit.jsonl · output/results.json · output/dashboard.html")


if __name__ == "__main__":
    main()
