#!/usr/bin/env python3
"""EXPLORATORY: does a read-time "recent history" digest (digest.py) help
mem-rfm on LongMemEval-S's multi-session / temporal / knowledge-update
questions, at matched total context?

Arms, all at the per-question budget amb_eval.py uses (hybrid-search's
published context_tokens, cl100k):
  base           mem-rfm as in amb_eval.py: turns by clamped sim x
                 rfm_prior(id), filled to the budget
  first-S        top-k filled to (1-S) of the budget, then a digest of the
                 user turns in time order under the rest; coarse blocks show
                 their FIRST turn (no query, no LLM)
  best-S         same, coarse blocks show their highest sim x prior turn

Stages:
  retrieve  contexts + evidence-session coverage for every target question
            (local, no LLM); writes coverage.json
  answer / judge / report: paired answer-level comparison of --arm vs base
            on --n-answer held-out target questions (claude -p; prompts,
            models and caching exactly as amb_eval.py)

The variant for the answer stage is chosen on the AMB dev split's
coverage; the answer stage samples from the held-out split only.

  AMB_DIR=... uv run --python 3.12 --with fastembed,numpy,tiktoken \
    python bench-quality/digest_eval.py --stage retrieve --out DIR --emb-cache DIR
"""
import argparse
import json
import os
import random
import sqlite3
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import amb_eval as A  # noqa: E402
import digest as DG  # noqa: E402

TYPES = ("multi-session", "temporal-reasoning", "knowledge-update")
SHARES = (0.15, 0.3)


def fmt(picked):
    return "\n\n".join(f"## Memory {j + 1}\n{t}" for j, t in enumerate(picked))


def topk(order, rows, cap):
    picked, used = [], 0
    for i in order:
        t = rows[i]["text"]
        if used + A.ntok(t) > cap:
            break
        picked.append(i)
        used += A.ntok(t)
    return picked


def build_unit(q, docs, emb, emb_cache, budget):
    """{arm: (context, shown_doc_ids)} for one question (= one LME unit)."""
    rows = []
    for d in sorted(docs, key=lambda d: d.get("timestamp") or ""):
        ts = A.iso_ts(d.get("timestamp"))
        for role, t in A.turns_of(d):
            rows.append({"id": len(rows) + 1, "text": t, "ts": ts, "role": role, "doc": d["id"]})
    embs = A.cached_encode(emb, [r["text"] for r in rows],
                           emb_cache and os.path.join(emb_cache, f"{q['user_id']}.npz"),
                           legacy_ok=True)
    db = sqlite3.connect(":memory:")
    A.rfm.register(db)
    db.execute("SELECT rfm_init()")
    db.executemany("INSERT INTO rfm_memories(id, content, created_at) VALUES (?,?,?)",
                   [(r["id"], r["text"][:200], r["ts"]) for r in rows])
    db.execute("SELECT rfm_config('now', ?)",
               (A.iso_ts(q["meta"].get("query_timestamp")) or rows[-1]["ts"],))
    qe = A.common.encode(emb, [q["query"]], kind="query")[0]
    sims = np.maximum(embs @ qe, 0.0)
    pri = dict(db.execute("SELECT id, rfm_prior(id) FROM rfm_memories"))
    db.close()
    score = sims * np.array([pri[r["id"]] for r in rows])
    order = list(np.argsort(-score, kind="stable"))

    out = {}
    base = topk(order, rows, budget)
    out["base"] = (fmt(rows[i]["text"] for i in base), set(base), set())
    base_tok = A.ntok(out["base"][0])
    users = [i for i, r in enumerate(rows) if r["role"] == "user"]
    for mode in ("first", "best"):
        items = [(rows[i]["ts"], rows[i]["text"].split(" user: ", 1)[-1],
                  float(score[i]) if mode == "best" else None) for i in users]
        for share in SHARES:
            plan = DG.plan(items, int(share * budget), ntok=A.ntok)
            dtext = "\n".join([DG.HEADER] + [p[3] for p in plan]) if plan else ""
            dsec = f"\n\n## {dtext}" if dtext else ""
            # Matched total: the digest arm's whole context (memory headers
            # included, which the budget fill does not count) may not
            # exceed the base arm's.
            cap = budget - A.ntok(dsec)
            while True:
                picked = topk(order, rows, cap)
                over = A.ntok(fmt(rows[i]["text"] for i in picked) + dsec) - base_tok
                if over <= 0:
                    break
                cap -= over
            out[f"{mode}-{share}"] = (fmt(rows[i]["text"] for i in picked) + dsec,
                                      set(picked), {users[p[2]] for p in plan})
    return rows, out


def norm(t):
    return " ".join(str(t).split())


def metrics(rows, gold_docs, gold_turns, ctx, full, dig):
    """Evidence coverage of one context. Sessions: any turn of a gold
    session shown (in full or as a digest line). Turns: the oracle's
    has_answer turns, shown in full (top-k) or at all (top-k or a clipped
    digest line)."""
    docs = {rows[i]["doc"] for i in full | dig}
    g = [i for i, r in enumerate(rows) if r["role"] == "user"
         and norm(r["text"].split(" user: ", 1)[-1]) in gold_turns]
    m = {"sess": len(gold_docs & docs) / len(gold_docs), "sess_all": gold_docs <= docs,
         "tok": A.ntok(ctx)}
    if g:
        m["turn_full"] = sum(i in full for i in g) / len(g)
        m["turn_any"] = sum(i in full or i in dig for i in g) / len(g)
        m["turn_all_any"] = all(i in full or i in dig for i in g)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True,
                    choices=["retrieve", "answer", "judge", "report"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--emb-cache", default=None)
    ap.add_argument("--oracle", default=None,
                    help="longmemeval_oracle.json, for has_answer turn labels")
    ap.add_argument("--limit", type=int, default=0, help="first N target questions only")
    ap.add_argument("--arm", default="best-0.15", help="digest arm for the answer stage")
    ap.add_argument("--n-answer", type=int, default=80)
    ap.add_argument("--answer-model", default="sonnet")
    ap.add_argument("--judge-model", default="haiku")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(A.AMB, "data", "longmemeval", "s")
    queries = A.load_gz(os.path.join(base, "queries.json.gz"))
    pub = {arm: A.published("longmemeval", arm) for arm in A.BASELINES}
    queries = [q for q in queries if all(q["id"] in pub[arm] for arm in pub)]
    dev = set(A.sample(queries, 200))
    qmap = {q["id"]: q for q in queries}
    # Abstention questions (no gold sessions) have no coverage to measure.
    target = sorted(q["id"] for q in queries if A.category(q) in TYPES and q["gold_ids"])
    if a.limit:
        target = target[:a.limit]
    budgets = {qid: pub["hybrid-search"][qid]["context_tokens"] for qid in qmap}
    ctx_path = os.path.join(a.out, "contexts.json")
    ctx = json.load(open(ctx_path)) if os.path.exists(ctx_path) else {}

    if a.stage == "retrieve":
        docs = A.load_gz(os.path.join(base, "documents.json.gz"))
        by_unit = defaultdict(list)
        for d in docs:
            by_unit[d["user_id"]].append(d)
        emb = A.common.get_embedder()
        oracle = {}
        if a.oracle:
            for x in json.load(open(a.oracle)):
                oracle[x["question_id"]] = {norm(t["content"]) for s in x["haystack_sessions"]
                                            for t in s if t.get("has_answer") and t["role"] == "user"}
        cov = json.load(open(os.path.join(a.out, "coverage.json"))) \
            if os.path.exists(os.path.join(a.out, "coverage.json")) else {}
        for n, qid in enumerate(target):
            if qid in cov:
                continue
            q = qmap[qid]
            rows, res = build_unit(q, by_unit[q["user_id"]], emb, a.emb_cache, budgets[qid])
            cov[qid] = {arm: metrics(rows, set(q["gold_ids"]), oracle.get(qid, set()), *v)
                        for arm, v in res.items()}
            ctx[qid] = {arm: v[0] for arm, v in res.items()}
            if n % 10 == 9:
                print(f"  {n + 1}/{len(target)}", flush=True)
                json.dump(cov, open(os.path.join(a.out, "coverage.json"), "w"))
                json.dump(ctx, open(ctx_path, "w"))
        json.dump(cov, open(os.path.join(a.out, "coverage.json"), "w"))
        json.dump(ctx, open(ctx_path, "w"))
        summary = {}
        for split in ("dev", "heldout", "all"):
            for cat in TYPES + ("all",):
                qs = [x for x in cov if (cat == "all" or A.category(qmap[x]) == cat)
                      and (split == "all" or (x in dev) == (split == "dev"))]
                if not qs:
                    continue
                arms = list(cov[qs[0]])
                row = {"n": len(qs)}
                for arm in arms:
                    row[arm] = {}
                    for m in ("sess", "sess_all", "turn_full", "turn_any", "turn_all_any", "tok"):
                        v = [cov[x][arm][m] for x in qs if m in cov[x][arm]]
                        row[arm][m] = round(float(np.mean(v)), 3)
                    if arm != "base":
                        for m in ("turn_full", "turn_any"):
                            d = [cov[x][arm][m] - cov[x]["base"][m] for x in qs if m in cov[x][arm]]
                            row[arm][f"d_{m}"] = [round(v, 3) for v in A.boot(d)]
                summary[f"{split}/{cat}"] = row
        json.dump(summary, open(os.path.join(a.out, "coverage_summary.json"), "w"), indent=1)
        print(json.dumps(summary, indent=1))
        return

    held = sorted(x for x in ctx if x not in dev)
    by = defaultdict(list)
    for x in held:
        by[A.category(qmap[x])].append(x)
    rng = random.Random(7)
    pick = []
    for cat in sorted(by):
        ids = sorted(by[cat])
        rng.shuffle(ids)
        pick += ids[:round(a.n_answer * len(ids) / len(held))]
    pick = sorted(pick)
    arms = ["base", a.arm]
    ds = A.amb_dataset("longmemeval")
    ans_path = os.path.join(a.out, "answers.jsonl")
    jud_path = os.path.join(a.out, "judgments.jsonl")
    if a.stage == "answer":
        def answer(arm, qid):
            q = qmap[qid]
            prompt = ds.build_rag_prompt(q["query"], ctx[qid][arm], "open", "s",
                                         None, dict(q["meta"]))
            return A.claude_json(prompt, a.answer_model, ["evidence", "answer"])
        A.run_cached(ans_path, a.jobs, answer,
                     [(f"{arm}|{qid}", arm, qid) for arm in arms for qid in pick])
        return
    answers = A.load_jsonl(ans_path)
    if a.stage == "judge":
        def judge(key):
            arm, qid = key.split("|", 1)
            q = qmap[qid]
            fn = ds.get_judge_prompt_fn(A.category(q), meta=q["meta"])
            v = A.claude_json(fn(q["query"], q["gold_answers"], str(answers[key]["answer"])),
                              a.judge_model, ["reason", "correct"])
            if v is not None:
                v["correct"] = v["correct"] in (True, "true", "True", "yes")
            return v
        A.run_cached(jud_path, a.jobs, judge, [(k, k) for k in sorted(answers)])
        return
    jud = {k: bool(r["correct"]) for k, r in A.load_jsonl(jud_path).items()}
    qs = [x for x in pick if all(f"{arm}|{x}" in jud for arm in arms)]
    d = [int(jud[f"{a.arm}|{x}"]) - int(jud[f"base|{x}"]) for x in qs]
    rep = {"n": len(qs), "arm": a.arm, "answer_model": a.answer_model,
           "judge_model": a.judge_model,
           "acc": {arm: round(float(np.mean([jud[f"{arm}|{x}"] for x in qs])), 4) for arm in arms},
           "paired": [round(v, 4) for v in A.boot(d)], "mcnemar": A.mcnemar(d),
           "by_category": {}}
    for cat in TYPES:
        cq = [x for x in qs if A.category(qmap[x]) == cat]
        if cq:
            dd = [int(jud[f"{a.arm}|{x}"]) - int(jud[f"base|{x}"]) for x in cq]
            rep["by_category"][cat] = {"n": len(cq), **{
                arm: round(float(np.mean([jud[f"{arm}|{x}"] for x in cq])), 3) for arm in arms},
                "paired": [round(v, 3) for v in A.boot(dd)]}
    json.dump(rep, open(os.path.join(a.out, "answer_report.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
