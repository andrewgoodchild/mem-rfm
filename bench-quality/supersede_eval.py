#!/usr/bin/env python3
"""Exploratory (NOT pre-registered; no RESULTS.md amendment): can bitemporal
supersession help LongMemEval-S at READ time, with no write-time LLM?

LongMemEval memories are per-turn dated rows and nothing ever calls
memory_update, so a superseded-version mechanism can only act through a
read-time route. Two are tested here, at retrieval level (no LLM calls):

  as_of      only memories valid at the question time are candidates
             (created_at <= question_date). 'strict' uses the timestamp,
             'day' the end of the question's calendar day.
  latest     'latest wins' among near-duplicates: a turn counts as
             superseded (invalid_at = the newer turn's time) when a LATER
             turn embeds within cosine tau of it. Embedding-only, so it is
             the cheapest possible write-time supersession detector;
             'drop' removes superseded turns, 'demote' scales their score.

Baseline is the frozen composition the shipped memory_search uses:
clamped sim x rfm_prior(id), engine computed, now = question time.

Metrics per question type: evidence-SESSION recall@k (share of
answer_session_ids with at least one turn in the top k), all-sessions
hit@k, and for knowledge-update the update preference (the first evidence
turn in the ranking comes from the latest evidence session) and
stale-in-top-k.

Run 2026-10-15 (n=500, MiniLM, k=10), exploratory: no read-time route
helps. as_of 'day' is an exact no-op (no session is dated after the
question's day); as_of 'strict' cuts temporal-reasoning session recall
0.821 -> 0.632 (same-day evidence timestamped after the question).
latest-wins trades evidence recall for update preference at every tau
(0.8: KU update-pref 0.449 -> 0.487, all-question recall -0.007;
0.6: 0.603 but recall -0.049, multi-session -0.077); tau >= 0.9 is ~inert.

Usage (embeddings come from replay.py / ku_eval.py's per-instance cache):
  python supersede_eval.py --data PATH/longmemeval_s_cleaned.json \
      --cache PATH/cache [--k 10,50]
"""
import argparse
import datetime as dt
import json
import os
from collections import defaultdict

import numpy as np

import common


def parse_ts(s):
    return dt.datetime.strptime(s, "%Y/%m/%d (%a) %H:%M").timestamp()


def day_end(s):
    d = dt.datetime.strptime(s, "%Y/%m/%d (%a) %H:%M")
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59).timestamp()


def superseded_mask(embs, ts, tau):
    """True where some strictly later turn is a near-duplicate (cos >= tau)."""
    sims = embs @ embs.T
    later = ts[None, :] > ts[:, None]
    return ((sims >= tau) & later).any(axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--k", default="10,50")
    ap.add_argument("--taus", default="0.8,0.9,0.95")
    ap.add_argument("--demote", type=float, default=0.7)
    ap.add_argument("--out", default=None, help="per-question jsonl")
    a = ap.parse_args()
    ks = [int(x) for x in a.k.split(",")]
    taus = [float(x) for x in a.taus.split(",")]
    data = json.load(open(a.data))

    conds = ["base", "asof_strict", "asof_day"]
    for t in taus:
        conds += [f"latest_drop{t}", f"latest_demote{t}"]
    agg = defaultdict(lambda: defaultdict(list))   # (cond, qtype) -> metric -> [v]
    per_q = []
    removed = defaultdict(list)
    missing = 0
    for inst in data:
        path = os.path.join(a.cache, f"{inst['question_id']}.npz")
        if not os.path.exists(path):
            missing += 1
            continue
        z = np.load(path)
        embs, qe = z["turns"], z["question"]
        rows, sess_of, ts_l, ev_turns = [], [], [], set()
        mid = 0
        for si, sess in enumerate(inst["haystack_sessions"]):
            ts = parse_ts(inst["haystack_dates"][si])
            for turn in sess:
                mid += 1
                rows.append((mid, turn["content"], ts))
                sess_of.append(inst["haystack_session_ids"][si])
                ts_l.append(ts)
                if turn.get("has_answer"):
                    ev_turns.add(mid)
        assert len(rows) == len(embs), inst["question_id"]
        ts = np.array(ts_l)
        q_ts = parse_ts(inst["question_date"])
        ev_sess = set(inst["answer_session_ids"])
        # knowledge-update: latest evidence session vs the earlier one(s)
        ev_dates = sorted({(parse_ts(inst["haystack_dates"][si]), sid)
                           for si, sid in enumerate(inst["haystack_session_ids"])
                           if sid in ev_sess})
        latest_sid = ev_dates[-1][1] if ev_dates else None

        store = common.MemoryStore(rows, embs)
        store.freeze(q_ts)
        ids = [r[0] for r in rows]
        prior = store.priors(ids)
        store.close()
        sims = np.maximum(embs @ qe, 0.0)
        base = sims * prior
        masks = {t: superseded_mask(embs, ts, t) for t in taus}

        qrec = {"qid": inst["question_id"], "type": inst["question_type"]}
        for cond in conds:
            score = base.copy()
            if cond == "asof_strict":
                score[ts > q_ts] = -1
            elif cond == "asof_day":
                score[ts > day_end(inst["question_date"])] = -1
            elif cond.startswith("latest_drop"):
                score[masks[float(cond[len("latest_drop"):])]] = -1
            elif cond.startswith("latest_demote"):
                m = masks[float(cond[len("latest_demote"):])]
                score[m] *= a.demote
            removed[cond].append(int((score < 0).sum()))
            order = np.argsort(-score, kind="stable")
            order = [i for i in order if score[i] >= 0]
            qt = inst["question_type"]
            for k in ks:
                top = order[:k]
                got = {sess_of[i] for i in top} & ev_sess
                m = {
                    f"sess_recall@{k}": len(got) / len(ev_sess) if ev_sess else None,
                    f"all_sess@{k}": float(got == ev_sess) if ev_sess else None,
                    f"turn_hit@{k}": float(any(ids[i] in ev_turns for i in top))
                    if ev_turns else None,
                }
                if qt == "knowledge-update" and len(ev_sess) >= 2:
                    evr = [i for i in top if sess_of[i] in ev_sess]
                    m[f"ku_update_pref@{k}"] = float(bool(evr) and sess_of[evr[0]] == latest_sid)
                    m[f"ku_stale_in@{k}"] = float(any(sess_of[i] != latest_sid for i in evr))
                    m[f"ku_fresh_in@{k}"] = float(any(sess_of[i] == latest_sid for i in evr))
                for key, v in m.items():
                    if v is None:
                        continue
                    agg[(cond, qt)][key].append(v)
                    agg[(cond, "ALL")][key].append(v)
                    qrec[f"{cond}:{key}"] = v
        per_q.append(qrec)

    if a.out:
        with open(a.out, "w") as f:
            for r in per_q:
                f.write(json.dumps(r) + "\n")
    print(f"questions: {len(per_q)} (missing cache {missing})")
    print("mean turns removed per question:",
          {c: round(float(np.mean(v)), 1) for c, v in removed.items()})
    types = sorted({t for _c, t in agg})
    for k in ks:
        for metric in (f"sess_recall@{k}", f"all_sess@{k}"):
            print(f"\n### {metric}")
            print("| cond | " + " | ".join(f"{t} (n={len(agg[('base', t)][metric])})"
                                          for t in types) + " |")
            print("|---" * (len(types) + 1) + "|")
            for c in conds:
                print(f"| {c} | " + " | ".join(
                    f"{np.mean(agg[(c, t)][metric]):.3f}" for t in types) + " |")
        print(f"\n### knowledge-update @ {k}")
        for c in conds:
            g = agg[(c, "knowledge-update")]
            print(f"  {c:22s} update_pref {np.mean(g[f'ku_update_pref@{k}']):.3f}  "
                  f"stale_in {np.mean(g[f'ku_stale_in@{k}']):.3f}  "
                  f"fresh_in {np.mean(g[f'ku_fresh_in@{k}']):.3f}  "
                  f"(n={len(g[f'ku_update_pref@{k}'])})")
    # paired deltas vs base for the headline metric, per type
    for k in ks:
        metric = f"sess_recall@{k}"
        print(f"\n### paired delta vs base, {metric} (95% bootstrap CI)")
        for c in conds[1:]:
            parts = []
            for t in types:
                key_c, key_b = f"{c}:{metric}", f"base:{metric}"
                d = [r[key_c] - r[key_b] for r in per_q
                     if (t == "ALL" or r["type"] == t) and key_c in r]
                lo, hi = common.bootstrap_ci(d)
                parts.append(f"{t}: {np.mean(d):+.3f} [{lo:+.3f},{hi:+.3f}]")
            print(f"  {c}: " + "; ".join(parts))


if __name__ == "__main__":
    main()
