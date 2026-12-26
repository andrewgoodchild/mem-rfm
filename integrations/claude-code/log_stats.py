#!/usr/bin/env python3
"""Summarise a dogfooding log written by server.py.

Three things can be true of a memory system in daily use, and only the third
is worth having:

  1. it runs            — searches return rows
  2. the prior is alive — rfm_prior varies across rows rather than sitting
                          at a constant, so something is being ranked
  3. it changes what you see — the returned set differs from what plain
                          similarity would have returned

and one more that decides whether ANY published finding here applies to your
usage: whether the loop is closed. Every result in this repository assumes
outcomes come back. If the client never calls memory_feedback, the value axis
is inert and you are running cosine similarity with extra steps.

Three standing measures follow, counted from the hooks' own lines
(2026-11-08, after Anthropic's agent-memory write-up, which reports each):

  exposure funnel    of the memories sessions were shown, how many the
                     assistant mentioned, acted on, and earned an outcome
  memory-work share  memory tool calls among all tool calls, the in-session
                     attention memory costs (their Sonnet 3.7 spent 17
                     steps reorganizing its notes)
  formation yield    bytes of memory formed per byte of conversation read,
                     and the verify pass's verdicts on what was formed

This applies the same rules the benchmark harness does (PROTOCOL.md
Amendments 11-12): a channel that never varies is reported as DEAD rather
than quietly averaged, and an exact zero is treated as a bug report.

Usage: log_stats.py [path-to-rfm-log.jsonl] [--days N]
"""
import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

import log_env  # sibling module; shared RFM_LOG contract with server.py

# log_env.resolve_log mirrors server.py's RFM_LOG semantics exactly: on/off
# sentinels keep the default path beside the database ($RFM_MEMORY_DB's
# directory), anything else IS the path. Reading RFM_LOG as a bare path here
# used to make RFM_LOG=1 (the server's own default spelling) resolve to a
# file literally named "1".
_DB_PATH = os.path.expanduser(
    os.environ.get("RFM_MEMORY_DB", "~/.sqlite-rfm/claude-code.db"))
_, DEFAULT = log_env.resolve_log(
    os.environ.get("RFM_LOG", "1"), os.path.dirname(_DB_PATH))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=DEFAULT)
    ap.add_argument("--days", type=float, default=None,
                    help="only consider the last N days")
    args = ap.parse_args()

    if not os.path.exists(args.path):
        sys.exit(f"no log at {args.path}\n"
                 "(the server writes one on first use; RFM_LOG=0 disables it)")

    cutoff = time.time() - args.days * 86400 if args.days else 0
    recs = []
    for line in open(args.path):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue                      # tolerate a torn final write
        if r.get("t", 0) >= cutoff:
            recs.append(r)

    if not recs:
        sys.exit("no records in window")

    ops = Counter(r["op"] for r in recs)
    searches = [r for r in recs if r["op"] == "search"]
    # Every path that writes an outcome, not only the tool: session_end (and
    # the mod) infer them, and the sweep judges them.
    outcomes = [r for r in recs
                if (r["op"] == "feedback" and "error" not in r)
                or r["op"] == "outcome_inferred"
                or (r["op"] == "sweep_judge" and r.get("outcome") is not None)]
    # Every path that shows a memory, for the same reason.
    shown = [r["id"] for s in searches for r in s["results"]]
    n_search = len(shown)
    for r in recs:
        if r["op"] in ("injection", "perturn_retrieval"):
            shown += r.get("injected", [])
        elif r["op"] == "jit_injection":
            shown.append(r["id"])

    span = (recs[-1]["t"] - recs[0]["t"]) / 86400
    print(f"=== {args.path} ===")
    print(f"{len(recs)} records over {span:.1f} days "
          f"({time.strftime('%Y-%m-%d', time.localtime(recs[0]['t']))} to "
          f"{time.strftime('%Y-%m-%d', time.localtime(recs[-1]['t']))})")
    print("  " + "  ".join(f"{k}={v}" for k, v in sorted(ops.items())))

    # ---- 1. loop closure -------------------------------------------------
    print("\n--- loop closure ---")
    if not shown:
        print("  no memories shown yet")
    else:
        rate = len(outcomes) / len(shown)
        print(f"  memories shown              : {len(shown)}"
              f"  (search {n_search}, hooks {len(shown) - n_search})")
        by_op = Counter(r["op"] for r in outcomes)
        print(f"  outcomes recorded           : {len(outcomes)}"
              f"  ({rate:.1%} of shown)"
              + "".join(f"  {k}={v}" for k, v in sorted(by_op.items())))
        pos = sum(1 for f in outcomes if f.get("outcome", 0) > 0)
        neg = sum(1 for f in outcomes if f.get("outcome", 0) < 0)
        if outcomes:
            print(f"  positive / negative         : {pos} / {neg}")
        if rate == 0:
            print("  OPEN LOOP — no outcome has ever been recorded. The value")
            print("  axis is inert; this is similarity search with a decay")
            print("  term. Every outcome-based finding in docs/findings.md")
            print("  is inapplicable to this store until outcomes arrive.")
        elif rate < 0.05:
            print("  SPARSE — under 5% of memories shown get an outcome. The value")
            print("  axis is mostly running on the neutral prior.")
        if outcomes and pos == len(outcomes):
            print("  NOTE: every outcome is positive. A signal with no negative")
            print("  cases cannot demote anything, which is most of the point.")

    # ---- 1b. usage accounting -------------------------------------------
    rec = sum(s.get("accesses_recorded", 0) for s in searches)
    sup = sum(s.get("accesses_suppressed", 0) for s in searches)
    if rec or sup:
        print("\n--- usage accounting ---")
        print(f"  accesses recorded            : {rec}")
        print(f"  suppressed as repeat-in-window: {sup}"
              f"  ({sup / max(rec + sup, 1):.1%})")
        if sup > rec:
            print("  Most retrievals are repeats inside the window. That is")
            print("  either a retry-heavy client or genuinely repetitive work;")
            print("  worth knowing which before reading the frequency axis.")

    # ---- 2. prior liveness ----------------------------------------------
    print("\n--- prior liveness ---")
    if searches:
        spreads = [s.get("prior_spread", 0.0) for s in searches]
        dead = sum(1 for x in spreads if x < 1e-9)
        print(f"  mean prior spread within a result set : "
              f"{sum(spreads)/len(spreads):.4f}")
        print(f"  searches where the prior was flat     : {dead}"
              f"/{len(searches)}")
        if dead == len(searches):
            print("  DEAD SIGNAL — the prior never varied across candidates.")
            print("  Expected while memories are new and unused; if it")
            print("  persists after real usage, something is wrong.")

    # ---- 3. does it change what you see ---------------------------------
    print("\n--- effect on results ---")
    if searches:
        changed = sum(1 for s in searches if s.get("set_changed"))
        reordered = sum(1 for s in searches if s.get("order_changed"))
        print(f"  searches where RFM changed the RETURNED SET : "
              f"{changed}/{len(searches)} ({changed/len(searches):.1%})")
        print(f"  searches where RFM changed the ORDER        : "
              f"{reordered}/{len(searches)} ({reordered/len(searches):.1%})")
        if reordered == 0:
            print("  RFM is not affecting retrieval at all — identical to")
            print("  plain cosine ranking over this window.")

    # ---- per-memory ------------------------------------------------------
    hits = Counter(shown)
    fb = defaultdict(lambda: [0, 0])
    for f in outcomes:
        if f.get("outcome"):
            fb[f["id"]][0 if f["outcome"] > 0 else 1] += 1
    rated = {f["id"] for f in outcomes}
    if hits:
        print("\n--- most shown ---")
        print("  id       shown  +ve  -ve")
        for mid, n in hits.most_common(10):
            p, m = fb[mid]
            print(f"  {mid:<5}{n:>9}{p:>5}{m:>5}")

    never = [mid for mid in hits if mid not in rated]
    if never:
        print(f"\n  {len(never)} memories shown but never given an outcome")

    # ---- 4. exposure funnel -----------------------------------------------
    ends = [r for r in recs if r["op"] == "session_end" and r.get("readable")]
    if ends:
        in_play = sum(r.get("in_play", 0) for r in ends)
        mentioned = sum(r.get("mentioned", 0) for r in ends)
        acted = sum(r.get("acted", 0) for r in ends)
        earned = sum(r.get("outcomes", 0) for r in ends)
        print("\n--- exposure funnel (per memory shown, over "
              f"{len(ends)} sessions) ---")
        print(f"  shown      : {in_play}")
        for name, n in (("mentioned", mentioned), ("acted on", acted),
                        ("outcome", earned)):
            print(f"  {name:<11}: {n:>5}  ({n / max(in_play, 1):.0%} of shown)")
        if in_play and not mentioned and all("mentioned" in r for r in ends):
            print("  Nothing shown was ever referred to. Either the memories")
            print("  do not apply to this work, or they are not being read.")

    # ---- 5. memory-work share -------------------------------------------
    calls = sum(r.get("tool_calls", 0) for r in ends)
    mem_calls = sum(r.get("memory_calls", 0) for r in ends)
    if calls:
        print("\n--- memory-work share ---")
        print(f"  memory tool calls / all tool calls : {mem_calls}/{calls}"
              f"  ({mem_calls / calls:.1%})")

    # ---- 6. formation yield ----------------------------------------------
    decides = [r for r in recs if r["op"] == "decide"]
    verifies = [r for r in recs if r["op"] == "verify"]
    if decides or verifies:
        print("\n--- formation yield ---")
    if decides:
        src = sum(r.get("source_chars", 0) for r in decides)
        formed = sum(r.get("formed_chars", 0) for r in decides)
        print(f"  conversations formed            : {len(decides)}")
        print(f"  memories formed / saved         : "
              f"{sum(r.get('formed', 0) for r in decides)} / "
              f"{sum(r.get('saved', 0) for r in decides)}")
        print(f"  store-to-source ratio (bytes)   : {formed / max(src, 1):.3f}")
        if src and formed / src > 0.5:
            print("  The memory layer is approaching its source in size, so it")
            print("  is abstracting little; a transcript search would do.")
    if verifies:
        byv = Counter(r.get("verdict") for r in verifies)
        print("  verify verdicts                 : "
              + "  ".join(f"{k}={v}" for k, v in sorted(byv.items())))


if __name__ == "__main__":
    main()
