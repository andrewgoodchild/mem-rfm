#!/usr/bin/env python3
"""EXPLORATORY (not pre-registered; touches no frozen parameter): does
activation over "used" accesses beat activation over every access?

Idea under test (tigerless-labs/agent-memory KIND_RECALL vs KIND_READ):
separate "shown" from "opened/used". In mem-rfm there is no observable
memory_get "open" -- the live A/B logs contain zero memory_get calls, and
memory_search already returns full content -- but the access ledger already
carries the distinction: an access whose `outcome` is non-NULL was acted on
(explicit memory_feedback, or session_end's acted_on() inference); a NULL
outcome was merely shown (search top-k).

Replays SessionStart injection (rank by rfm_score alone, as
hooks/session_start.py does) at every logged session start, recomputing the
prior from rfm_accesses rows before that instant, with shown-only accesses
weighted w in {1 (current), .5, .25, 0 (used only)}. Exact BLA (bla_exact
analogue) for every variant so they differ only in the weights. Ground
truth: the session's own logged outcomes (feedback + outcome_inferred).

Known biases, disclosed: ground truth is conditioned on what the as-run
policy (= variant w=1) surfaced, which favours w=1; positives come from the
same acted_on() detector that defines "used", so part of any gain is
autocorrelation of reuse across sessions of one task family.

Reads the untracked per-run DBs: run from the main checkout, or point
LIVE_AB at it. Read-only.
"""
import collections
import json
import math
import os
import random
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import mem_rfm as R  # noqa: E402

B = os.environ.get("LIVE_AB", HERE)
DIRS = ["pilot2", "pilot4", "reval-pytest", "reval-sphinx", "reval-xarray",
        "synth", "synth6", "track10", "track11", "track13", "track19"]
D = dict(R.DEFAULTS)
VARIANTS = {"(a) all accesses": 1.0, "(c) shown=0.5": 0.5,
            "(c) shown=0.25": 0.25, "(b) used only": 0.0}


def activation(acc, now, created, w_shown):
    terms = [(1.0 if o is not None else w_shown)
             * max(now - t, R.EPS) ** -D["decay"] for t, o in acc if t < now]
    terms = [x for x in terms if x > 0]
    if not terms:      # never (usefully) accessed: creation as one virtual use
        return -D["decay"] * math.log(max(now - created, R.EPS))
    return math.log(sum(terms))


def value_at(acc, now):
    v, n = 0.0, 0
    for t, o in sorted(acc):
        if t < now and o is not None:
            v = R.ewma_update(v, n, o, D["lambda"])
            n += 1
    return R.shrink(v, n, D["shrink_k"])


def score(acc, now, created, w_shown):
    return R.score_p(activation(acc, now, created, w_shown), value_at(acc, now),
                     D["w_a"], D["w_v"], D["theta"], D["s"])


def load():
    sessions = []
    for d in DIRS:
        dbp = os.path.join(B, d, "rfm-memory.db")
        if not os.path.exists(dbp):
            continue
        db = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
        created = dict(db.execute("SELECT id, created_at FROM rfm_memories"))
        acc = collections.defaultdict(list)
        for m, t, o in db.execute(
                "SELECT memory_id, accessed_at, outcome FROM rfm_accesses"):
            acc[m].append((t, o))
        cur = None
        for line in open(os.path.join(B, d, "rfm-log.jsonl")):
            r = json.loads(line)
            if r["op"] == "injection":
                cur = {"dir": d, "t0": r["t"], "pos": set(), "neg": set(),
                       "acc": acc, "created": created,
                       "cands": [i for i, c in created.items() if c < r["t"]]}
                sessions.append(cur)
            elif (r["op"] in ("feedback", "outcome_inferred") and cur
                  and "error" not in r and r.get("outcome")):
                (cur["pos"] if r["outcome"] > 0 else cur["neg"]).add(r["id"])
            elif r["op"] == "session_end":
                cur = None
    return [s for s in sessions if (s["pos"] | s["neg"]) & set(s["cands"])]


def per_session(s, w, k):
    sc = {i: score(s["acc"][i], s["t0"], s["created"][i], w) for i in s["cands"]}
    top = set(sorted(s["cands"], key=lambda i: -sc[i])[:k])
    cands = set(s["cands"])
    pos, neg = s["pos"] & cands, s["neg"] & cands

    def cmp(p, q):
        return 1.0 if sc[p] > sc[q] else 0.5 if sc[p] == sc[q] else 0.0
    return dict(hits=len(top & pos), harm=len(top & neg), npos=len(pos),
                pr=[cmp(p, q) for p in pos for q in cands - pos])


def auc(lab, idx, w, k=5):
    pr = [x for i in idx for x in per_session(lab[i], w, k)["pr"]]
    return sum(pr) / len(pr) if pr else float("nan"), len(pr)


def ci(xs):
    xs = sorted(x for x in xs if x == x)
    return xs[int(.025 * len(xs))], xs[int(.975 * len(xs))]


def main():
    lab = load()
    if not lab:
        sys.exit(f"no per-run DBs under {B}; set LIVE_AB to the main checkout")
    print(f"labelled sessions n={len(lab)}  positives="
          f"{sum(len(s['pos'] & set(s['cands'])) for s in lab)}  negatives="
          f"{sum(len(s['neg'] & set(s['cands'])) for s in lab)}")
    random.seed(1)
    boot = [[random.randrange(len(lab)) for _ in lab] for _ in range(1000)]
    print(f"\n{'variant':18} hits@3 hits@5  AUC(pos>rest) [95% CI, session bootstrap] pairs")
    for name, w in VARIANTS.items():
        h3 = sum(per_session(s, w, 3)["hits"] for s in lab)
        h5 = sum(per_session(s, w, 5)["hits"] for s in lab)
        a, n = auc(lab, range(len(lab)), w)
        lo, hi = ci(auc(lab, b, w)[0] for b in boot)
        print(f"{name:18} {h3:6} {h5:6}  {a:.3f} [{lo:.2f}, {hi:.2f}] {n}")
    full = auc(lab, range(len(lab)), 0.0)[0] - auc(lab, range(len(lab)), 1.0)[0]
    lo, hi = ci(auc(lab, b, 0.0)[0] - auc(lab, b, 1.0)[0] for b in boot)
    print(f"\npaired (b)-(a): {full:+.3f}  session-bootstrap 95% CI [{lo:+.3f}, {hi:+.3f}]")
    dirs = sorted({s["dir"] for s in lab})
    random.seed(2)
    diffs = []
    for _ in range(1000):
        idx = [i for d in (random.choice(dirs) for _ in dirs)
               for i, s in enumerate(lab) if s["dir"] == d]
        diffs.append(auc(lab, idx, 0.0)[0] - auc(lab, idx, 1.0)[0])
    lo, hi = ci(diffs)
    print(f"paired (b)-(a): run-cluster bootstrap ({len(dirs)} runs) 95% CI [{lo:+.3f}, {hi:+.3f}]")
    print("\nper run AUC(pos>rest): (a) vs (b)")
    for d in dirs:
        idx = [i for i, s in enumerate(lab) if s["dir"] == d]
        print(f"  {d:14} n={len(idx):3}  {auc(lab, idx, 1.0)[0]:.3f}  {auc(lab, idx, 0.0)[0]:.3f}")


if __name__ == "__main__":
    main()
