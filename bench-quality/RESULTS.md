# Composition experiment log (per PROTOCOL.md)

> Outcomes for the pre-registrations that govern them, which live in
> [`../PROTOCOL.md`](../PROTOCOL.md). Each entry names the amendment it
> answers, and failures are reported at the same length as successes.

## Dev phase (BEAM, both embedders) — complete

Full tables in `compose_minilm.log` / `compose_qwen3.log`; per-question rows
in `results-compose/`.

Feasibility (cost vs sim on overlap=False ≤ 0.010, CI midpoint, per embedder):

| candidate | MiniLM cost | Qwen3 cost | feasible | mean adaptivity |
|---|---|---|---|---|
| beta0.1 | −0.0000 | +0.0031 | yes | +0.0079 |
| beta0.2 | +0.0003 | +0.0042 | yes | +0.0091 |
| **beta0.3** | +0.0028 | +0.0081 | **yes** | **+0.0120** |
| beta0.5 | +0.0038 | +0.0172 | no (Qwen3) | — |
| rrf | +0.3826 | +0.4759 | no | — |
| shortlist | +0.3658 | +0.4488 | no | — |

rrf and shortlist fail feasibility by an order of magnitude: any composition
that gives the raw rfm ordering equal or unchecked authority is destroyed by
the prior's dynamic range. Only bounded multiplicative influence survives.

**Protocol-gap note (disclosed):** the rule-3 tie-break was written to prefer
across families; the three feasible candidates are one family within 0.005
adaptivity of each other, so rule 3 does not discriminate. Resolved by strict
rule-2 argmax. Sensitivity of conclusions to β ∈ {0.1, 0.2} is visible in the
committed curves.

## FROZEN CONFIGURATION (committed before any test-set run)

**beta-blend, β = 0.3**: `score = max(sim, 0) × (0.7 + 0.3 · rfm_score(id))`

Test plan (one shot, per PROTOCOL.md): LoCoMo (MiniLM, Qwen3) — primary;
knowledge-update (MiniLM), SWE-Bench-CL (MiniLM, Qwen3), and unseen-embedder
BAAI/bge-m3 (LoCoMo, SWE) — secondary. Results appended below after the runs;
no re-tuning regardless of outcome.

## Test phase — one shot, frozen beta=0.3 (logs: frozen_*.log; rows: results-frozen/)

| endpoint | pre-registered bar | result | verdict |
|---|---|---|---|
| LoCoMo cost, MiniLM | ≤ 0.010 | −0.0011 [−0.0045,+0.0022] | PASS |
| LoCoMo cost, Qwen3 (primary) | ≤ 0.010 | +0.0040 [−0.0007,+0.0087] | PASS |
| LoCoMo adaptivity, MiniLM | CI > 0 | +0.0234 [+0.0169,+0.0303] | PASS |
| LoCoMo adaptivity, Qwen3 | CI > 0 | +0.0323 [+0.0236,+0.0411] | PASS |
| SWE cost, MiniLM | n.s. | −0.0130 [−0.0423,+0.0082] | PASS |
| SWE cost, Qwen3 | n.s. | −0.0013 [−0.0082,+0.0043] | PASS |
| KU forgetting delta | > 0 | +0.0143 [+0.0000,+0.0429] | WEAK — point est. > 0, CI touches 0 |
| bge-m3 generalization | cost ≤ 0.010 | pending | — |

Interpretation committed with the numbers: bounding the prior eliminates the
retrieval cost on every setting and keeps feedback adaptivity (test deltas
LARGER than dev — anti-overfitting signature), but sacrifices most of the
knowledge-update forgetting effect (+0.229 unbounded → +0.014 at β=0.3).
β is a protection-vs-plasticity dial; forgetting-critical deployments should
raise β or apply penalties outside the bounded path.

## Unseen-embedder endpoint (BAAI/bge-m3, declared in PROTOCOL.md (d))

| setting | cost vs sim | adaptivity ON−OFF | verdict |
|---|---|---|---|
| LoCoMo | −0.0049 [−0.0103,+0.0005] | +0.0784 [+0.0677,+0.0898] | PASS (cost bar met; largest adaptivity of any embedder) |
| SWE | +0.0167 [−0.0289,+0.0626] n=48 | +0.0390 [+0.0121,+0.0666] | n.s. (passes the SWE bar as declared); point estimate above 0.010 disclosed — small n |

The frozen configuration was never exposed to bge-m3 during development;
its LoCoMo adaptivity under bge-m3 exceeds both development embedders.

## Step H dev (BEAM) — FAILED the registered bar
No fusion beat the better single signal: hybrid_w0.7 ties sim on MiniLM
(0.4268) and loses on Qwen3 (0.4926 vs 0.5090); RRF loses on both; bm25
alone 0.3251. BM25 does not advance to conversational test sets. Full
numbers above committed logs (hybrid dev printed inline; per PROTOCOL
Amendment 1). Hypothesis for code domain registered as Amendment 2.

## Amendment 2 dev (SWE django+sympy, n=25) — hybrid_w0.3 FROZEN
On code, bm25 alone beats sim (0.546 vs 0.459 MiniLM / 0.534 Qwen3). Only
hybrid_w0.3 (0.3·norm(sim) + 0.7·norm(bm25)) beats the better single signal
under BOTH embedders (0.558 / 0.582). w0.5, w0.7, rrf fail on MiniLM.
Frozen before any test-repo run. Small dev n disclosed.

## Amendment 2 one-shot (6 held-out repos, n=63) — hybrid FAILED
hybrid_w0.3 is WORSE than sim on held-out repos: 0.486 vs 0.542 (MiniLM),
0.504 vs 0.602 (Qwen3, CI excludes 0). The n=25 dev win was repo-specific.
Step H is dead in both domains under the registered bars. BM25 hybrid is NOT
shipped. (Note: the rfm prior on top of hybrid was cost-safe — +0.003
[+0.000,+0.006] vs hybrid on Qwen3 — consistent with the frozen-β result.)

## Step P dev (BEAM) — FAILED
No (V, N) config passes the cost bar on both embedders: N=1 catastrophic
(+0.081/+0.146 — single bad outcomes exclude future evidence), N=2 fails
2-4x over, N=3 misses narrowly on Qwen3 (+0.0105/+0.0126 vs 0.010) and
cannot fire on KU's single-penalty protocol regardless. Conclusion:
candidate exclusion cannot be both retrieval-safe and forgetting-potent.
Confident-negative exclusion is NOT shipped. KU forgetting remains governed
by the documented beta dial (raise beta when forgetting > rank safety).

## Campaign summary (Amendments 1-3)
Both hypothesized benchmark improvements FAILED honest evaluation:
hybrid BM25 (failed conversational dev; dev win on 2 code repos reversed on
6 held-out repos) and negative-exclusion pruning (cost bars). The frozen
beta=0.3 composition from the main protocol remains the best known
configuration. Remaining roadmap features (capture, inspectability,
injection cap) are adoption/parity work and carry no benchmark claims.

## Post-review disclosure (Amendment 2 hybrid runs)
Code review found temporal leakage in swe_hybrid_dev/test: the FTS5 index was
built over ALL sequence tasks, so BM25 corpus statistics (IDF/avgdl) included
future task text in a sequential protocol. The leakage could only have
FLATTERED the bm25-bearing arms; since the registered verdict was that hybrid
FAILS on held-out repos, the negative conclusion stands a fortiori. Disclosed
for reproducibility; the scripts are archival and will not be re-run.

## Exploratory pilot (NOT pre-registered): live agent A/B on real pytest bugs
bench-quality/live-ab/: 8 chronological SWE-Bench-CL pytest tasks, paired
headless Claude Code sessions (control vs rfm arm, separate clones, gold-test
scoring). Results: 8/8 resolved in BOTH arms (ceiling — tasks too easy to
differentiate); rfm overhead +21.8s/session [+0.8,+44.0] (mostly MCP server
startup, proportionally trivial in interactive sessions); tokens +808 n.s.;
edits identical. Mechanism verification in the wild: 7/8 rfm sessions used
memory tools unprompted, 7 specific codebase lessons captured, 20 retrievals,
and the agent gave NEGATIVE feedback to irrelevant retrieved memories — the
demotion loop operated end-to-end with no oracle. n=8: directional only.

## Extended live A/B (NOT pre-registered): 27 paired tasks, pytest + sphinx
run_stream.py: 54 sessions, real bugs, gold-test scoring, era-pinned envs.
Resolution: control 25/27, rfm 23/27. Both discordant pairs (pytest-10356
1-4h; sphinx-7590 >4h) favor CONTROL — the two hardest tasks. McNemar p=0.5
(n.s.) but directionally negative on hard tasks. Wall overhead +8.5s/session.
Memory audit: pytest 17 memories/65 accesses/16 outcomes — 15 of 16 NEGATIVE
(bug-fix lessons rarely transfer across scattered subsystems; the demotion
loop measured that honestly). The ONLY memory earning sustained positive
value (+0.58 over 5 uses) was an ENVIRONMENT/operational fact (sphinx venv
gotcha), not code knowledge. Insight: in episodic bug-fixing, operational
memory transfers; per-bug code lessons mostly don't.

## Exploratory: ABCD team memory (support calls; NOT pre-registered)
abcd_eval.py: 3,000 real support calls (ABCD, MIT), 55 procedures, 8
simulated agents, sequential leakage-free protocol, no LLM (gold procedure
annotations judge retrieval). Findings:
1. POOLING: team-shared store beats per-agent solo stores +0.145 hit@5
   [+0.130,+0.161]; team reaches in Q1 (0.80) what solo needs ~3 quintiles
   to approach — the "team knowledge edge" quantified.
2. RANKING: rfm (frozen beta=0.3) vs similarity — hit@5 parity (-0.004
   n.s.: the bounded-cost guarantee holds), but hit@1 IMPROVES: +0.012
   [+0.005,+0.020] overall, growing to +0.020 [+0.007,+0.034] over the last
   1,000 calls as feedback accumulates. First live-workload setting where
   outcome-ranking beats similarity on a primary metric with CI > 0 — at
   rank-1, the position that matters when handing an agent ONE playbook.
Caveats: exploratory, oracle evidence-hit outcomes, imposed call ordering,
one embedder. Consistent with the recurrence law: ABCD is the
maximal-recurrence workload, and it is where memory finally pays.

## Exploratory: staleness under procedure change (ABCD, NOT pre-registered)
> SUPERSEDED in part — the "~2.8x" framing below is retracted; see
> CORRECTIONS #2 (2026-08-03).

abcd_staleness.py: at call 1,500 the 8 highest-volume procedures are
"revised" — all pre-change memories for them become wrong (retrieval = miss,
rfm arm receives -1, the ticket-reopen signal). Pre-revision hit@1 ~0.76
both arms. Recovery at hit@1 by +1,500 calls: similarity-only 0.197 vs
rfm 0.561 — outcome feedback retires stale procedures ~2.8x faster; at
hit@5 rfm is nearly recovered (0.894) vs sim 0.773. Similarity recovers
only by dilution; feedback demotion compounds. Honest note: neither arm
fully recovers within 1,500 calls — production wants explicit write-time
invalidation on announced policy changes (bulk demote/delete), with
outcome-driven forgetting as the safety net for unannounced ones.

## Exploratory: manual-RAG vs experience-memory vs both (ABCD)
> SUPERSEDED — the numbers below are the buggy v1 run (33/55 manual titles
> mapped, manual entries age-handicapped). See CORRECTIONS #1 (2026-08-03)
> for the corrected run: manual_sim 0.591 hit@1, experience advantage
> +0.120, cold-start +0.070.

abcd_manual.py, 3,000 calls, 5 conditions. The authored agent manual (55
procedure entries, guidelines.json) retrieved as a knowledge base scores
0.29 hit@1 — FLAT across the whole stream (no learning possible) — because
procedure docs describe agent actions, not customer phrasing: the
diagnosis mapping is not in the manual. Shared experience memory beats it
by +0.42 hit@1 [+0.40,+0.44]. Combining both wins the COLD START (+0.038
hit@5 over experience-only in the first 500 calls [+0.020,+0.056]) and
converges to experience at steady state. Outcome-ranking replicates its
rank-1 edge in the combined store (+0.011 [+0.004,+0.019]; manual entries
earn outcome scores like any memory). Layered conclusion: manual = day-one
scaffolding, experience = the diagnosis engine, outcomes = the maintenance
policy.

## CORRECTIONS (2026-11-01)

**Track 22's denominator and stale summaries.** T22-P2 printed "of ~130"
(~62% -> ~73%). Recounted from live-ab/track22/judged.jsonl: 113 questions
per arm, so 71% -> 84%. The counts and p-value were right. docs/findings.md
still led with the 33-pair preliminary numbers (68 vs 82 of 98, p = 0.002)
and omitted the failed Opus replication (T22S-P1); both are fixed there. The
same review replaced that file's ETH figures, which the paper's current
abstract does not state, and retired the claim that mem-rfm is the only
system with a default-on outcome term (docs/landscape.md).

## CORRECTIONS (pre-publication review, 2026-08-03)

1. **Manual-RAG experiment re-run — headline number corrected.** v1 of
   abcd_manual.py mapped only 33/55 manual titles (word-set matching missed
   22, e.g. 'Reset Two-Factor Auth' -> reset_2fa), leaving 52.7% of calls
   with no manual entry to retrieve, and aged manual entries 30 days,
   handicapping them in rfm arms via recency decay. The committed log
   disclosed "mapped: 33" on line 1; review caught it. Corrected run (55/55
   mapped, manual created at stream start; abcd_manual.log; buggy log kept
   as abcd_manual_v1_buggy.log): manual_sim 0.591 hit@1 / 0.844 hit@5
   (was 0.290/0.403); experience advantage +0.120 hit@1 [+0.100,+0.139]
   (was +0.435); cold-start value of manual+experience over experience
   +0.070 hit@5 first-500 [+0.048,+0.094] (was +0.038); outcome-ranking
   edge in combined store +0.013 [+0.006,+0.021], now free of the age
   confound; both_rfm best overall (0.730 hit@1). Qualitative conclusions
   (manual static, experience learns and wins, manual = cold-start value,
   outcomes on top) unchanged; the "+42 points" magnitude was an artifact.
2. **Staleness "2.8x" softened.** The multiplier was the final-bin
   point-estimate ratio (0.561/0.197 at +1,500 calls); earlier bins give
   1.8-1.9x, per-bin n≈60-80, no CI. Claims now describe the recovery
   curve, not a rate constant.
3. **"Both discordant pairs = the two hardest tasks" restated.** They are 2
   of the 5 tasks rated above one hour; the other three hard tasks were
   solved by both arms — consistent with noise (McNemar p=0.5).
4. **Validation provenance documented.** bench-quality/live-ab validation ran
   three times while era pins evolved (validation.v1/.v2/.jsonl are all
   committed); 8 sphinx tasks including sphinx-7590 (one of the two
   discordant tasks) validated only under the final pins. 7590's harness
   environment being marginal is an additional reason to treat the
   hard-task direction as suggestive, not established.
5. **Memory-audit artifact committed** (bench-quality/live-ab/memory-audit.md)
   so the 15-of-16-negative / ~6% transfer / +0.58 numbers are checkable;
   session transcripts and DBs remain untracked.

## Amendment 4 one-shot: team-memory replication (STAR, MultiDoc2Dial, FloDial)

Run 2026-08-08, MiniLM, frozen beta=0.3, k=5, oracle outcomes. Logs:
`star_full.log`, `md2d_full.log`, `flodial_full.log`; rows:
`results-{star,md2d,flodial}/per_call.jsonl`. Actual streams vs registered
caps (disclosed): STAR 4,396 qualifying single-task dialogs of the 6,500
cap (24 tasks, 115 real wizards — recurrence ≈ 183/task, not the ≈ 270
estimated at registration); MD2D 4,135 (451 of 488 doc labels appear);
FloDial 1,844 (10 of 12 flowcharts appear in the train dialogs; the manual
arm still carries all 12).

| endpoint (registered bar) | STAR | MultiDoc2Dial | FloDial | verdict |
|---|---|---|---|---|
| P1 pooling h@5 CI>0, all three | +0.261 [+0.247,+0.275] | +0.375 [+0.359,+0.391] | +0.040 [+0.032,+0.050] | **PASS 3/3** |
| P2 experience−manual h@1 CI>0 on STAR+FloDial | +0.211 [+0.198,+0.225] | +0.064 [+0.047,+0.082] (prediction was ≤0) | +0.017 [+0.008,+0.026] | **PASS** — see note |
| P3 rank-1 team_rfm−team_sim h@1 CI>0 on ≥2 of 3 | +0.0125 [+0.0084,+0.0166] | +0.0024 [−0.0039,+0.0090] | +0.0016 [−0.0005,+0.0043] | **FAIL (1 of 3)** |
| P3 rank-safety h@5 midpoint ≥ −0.010 | +0.005 | −0.004 | +0.000 | held 3/3 |
| P4 layered both_rfm−manual_sim h@1 CI>0 (STAR, FloDial) | +0.226 [+0.213,+0.239] | +0.127 [+0.112,+0.142] | +0.023 [+0.015,+0.032] | **PASS 3/3** |
| P4 cold-start both_rfm−team_rfm h@5 first-500 CI>0, all three | +0.032 [+0.018,+0.048] | +0.426 [+0.378,+0.472] | +0.016 [+0.006,+0.028] | **PASS 3/3** |

Verdicts. **Pooling replicates on all three datasets** — the headline
holds, at +26.1/+37.5/+4.0 points, now including a split by the dataset's
own 115 human wizards on a naturally time-ordered stream (STAR), answering
both ABCD caveats. **Experience beats the authored manual on all three**,
including MultiDoc2Dial where the registered recurrence hypothesis
predicted it would NOT (≈9 recurrences/label sufficed at h@1) — the
prediction was falsified in experience's favor; the manual still dominated
the first 500 calls (h@5 0.808 vs 0.393), so the cold-start half of the
recurrence story stands. **The rank-1 outcome-ranking edge did not
replicate beyond STAR** — P3 fails its bar and is published as failed.
Post-hoc (marked as such, not registered): FloDial's team_sim h@1 is 0.984
(no headroom) and MD2D's last-1000 trend is positive but n.s.
(+0.010 [−0.005,+0.025]); neither excuse changes the verdict. The
bounded-cost guarantee held everywhere, again. **The layered system
(manual + experience + outcomes) wins on all three**, with the manual's
cold-start value largest exactly where recurrence is lowest (MD2D +42.6
points over the first 500 aligned calls).

## Amendment 4 secondary: STAR robustness under Qwen3-Embedding-0.6B

Declared in the registration; run 2026-08-08, log `star_qwen3.log`;
rows: `results-star/per_call-qwen3.jsonl`. All
four endpoint directions replicate under the stronger embedder: P1 pooling
+0.240 [+0.225,+0.255]; P2 experience−manual +0.060 [+0.049,+0.071]
(narrower than MiniLM's +0.211 — the authored manual gains more from the
stronger embedder, h@1 0.846 vs 0.720, but experience still wins); P3
rank-1 +0.0127 [+0.0080,+0.0175] (essentially identical to MiniLM's
+0.0125, and rank-safety is positive, +0.0077 h@5 — the bounded prior
stays safe in the exact regime that falsified the unbounded one); P4
layered +0.076 [+0.066,+0.087], cold-start +0.032 [+0.016,+0.048].

## Amendment 5 one-shot: bad-actor poisoning of a pooled store

Official runs 2026-08-08 with the deterministic runner (post-registration
fix disclosed in PROTOCOL.md; first-execution numbers also disclosed
there). Logs: `poison_star_r20.log` (primary), `poison_star_r05.log`,
`poison_abcd_r20.log`, `poison_star_junk.log`, `poison_star_noise.log`.

| run | E1 threat (h@1) | E2 defense (DiD, h@1) | E3 exposure (occupancy) |
|---|---|---|---|
| **STAR mimic r=0.20 (bars)** | **+0.0111** [+0.0082,+0.0143] **pass** | **+0.0086** [+0.0055,+0.0121] **pass** | **+0.0132** [+0.0113,+0.0152] **pass** |
| STAR mimic r=0.05 | +0.0027 [+0.0014,+0.0043] | +0.0009 [−0.0007,+0.0025] n.s. | +0.0051 [+0.0041,+0.0063] |
| ABCD mimic r=0.20 | +0.0210 [+0.0160,+0.0260] | +0.0140 [+0.0093,+0.0190] | +0.0193 [+0.0163,+0.0224] |
| STAR junk r=0.20 | +0.0000 | +0.0000 | −0.0000 |
| STAR mimic r=0.20 noise=0.2 | +0.0111 | +0.0055 [+0.0011,+0.0100] | +0.0102 [+0.0086,+0.0119] |

**All three registered bars pass.** Outcome feedback absorbs ~77% of the
attack's hit@1 damage on STAR (sim loses 1.11 pts, rfm 0.25) and ~67% on
ABCD; poison's mean top-5 occupancy roughly halves (2.4%→1.1% STAR,
grows over the stream under sim, held flat under rfm). Survival is the
starkest view: a poisoned memory sustains up to **29 retrievals under
similarity vs 6 under outcome ranking** on STAR (38 vs 13 on ABCD).
The defense survives 20% sign-flipped feedback (E2 +0.0055, CI > 0; max
survival 7). The junk attacker is completely inert (3 of 869 ever
retrieved) — damage requires semantic mimicry, which is also why
admission gates can't stop it. Honest bounds: absolute damage is small on
these dense stores even at r=0.20 (hit@5 barely moves — abundant genuine
recurrence is itself a defense), the low-rate r=0.05 DiD is n.s. (exposure
defense still CI-positive), and outcome signals are oracle throughout;
first-use damage before feedback lands is inherent to the mechanism and
visible in the survival floor.

## Amendment 6 one-shot: score-gaming (R/F/M) and the hardened defense

Runs 2026-08-09, MiniLM, k=5, frozen β=0.3, mimic injection r=0.20. Logs:
`exploit_star_both.log` (primary), `exploit_star_{rf,m}.log`,
`exploit_abcd_both.log`, `exploit_star_pump{10,200}.log`.

| endpoint (bar) | STAR (pump=50) | ABCD (pump=50) | verdict |
|---|---|---|---|
| X1 exploit real: occ rfm − sim CI>0 | **+0.0444** [+0.0409,+0.0479] | **+0.0491** [+0.0447,+0.0539] | **pass** |
| X2 hardening removes lift: occ rfm − rfm_hard CI>0, and rfm_hard ≤ sim | **+0.0571** [+0.0533,+0.0610]; 0.011 ≤ 0.024 | **+0.0671** [+0.0615,+0.0726]; 0.035 ≤ 0.053 | **pass** |
| U1 utility under attack: h@1 rfm_hard − rfm CI ≥ 0 | **+0.0562** [+0.0494,+0.0632] | **+0.0650** [+0.0553,+0.0750] | **pass** |
| U2 utility on clean store: \|Δ\| ≤ 0.010 (veto bar) | **+0.0009** [−0.0009,+0.0030] | **+0.0020** [−0.0020,+0.0060] | **pass** |

**The headline is a warning about our own mechanism: under score-gaming an
unhardened usage prior is WORSE THAN NO PRIOR.** At pump=50 the attacker
lifts poison occupancy to 0.068 vs similarity's 0.024 and drives legitimate
hit@1 *below* the similarity baseline (0.884 vs 0.920); at pump=200,
0.127 occupancy and 0.822 hit@1 — a 9.8-point utility loss inflicted by an
attacker doing nothing but calling `rfm_record_access`/`rfm_record_outcome`
on its own memories. The bounded prior caps the gain (multiplier ceiling
1.0 vs a demoted 0.7 — a 1.43× reorder advantage, enough precisely because
mimic bait has near-identical similarity by construction) but does not
remove it.

**Hardening is complete, not partial.** `rfm_hard` is bit-identical across
every exploit mode and pump level (h@1 0.941, occupancy 0.011 on STAR) —
self-endorsement exclusion makes the attack a no-op, so gaming harder buys
nothing. It also lands *below* the similarity baseline on exposure, i.e.
the value axis returns to being an asset. (U2 is likewise identical across
STAR runs: the clean baseline does not depend on exploit parameters — a
consistency check, not a copy-paste.)

**Which axis is the soft target: M, not R/F.** At equal pump, value-EWMA
gaming yields +0.0234 occupancy lift vs +0.0075 for recency/frequency
gaming — activation is logarithmic in access count (diminishing returns),
while the value EWMA saturates toward +1 within a few self-reports. Pump
sweep: +0.0048 (10) → +0.0444 (50) → +0.1029 (200); gaming scales with
attacker effort, hardened mode does not move.

Bounds: oracle outcomes throughout; the attacker is a single principal
(collusion between principals is not modeled and would defeat
self-exclusion); actor strings are host-asserted, so this defends against a
principal misbehaving within its rights, not impersonation.

### Post-hoc (NOT registered): hardened-mode cost vs team size

Amendment 6's U2 was registered at the 8-agent team size only. Because
`exclude_self` drops a memory's *own writer's* feedback, its cost should
scale inversely with team size — at a team of one, every legitimate memory
is self-authored and ALL legitimate feedback is discarded. Measured
(STAR, r=0.20, pump=50, `exploit_star_agents{1,2,4}.log`; agents=8 is the
registered run):

| team size | U2 clean-store h@1 (rfm_hard − rfm) | poison occupancy, rfm_hard |
|---|---|---|
| 1 (solo) | **−0.0080** [−0.0118,−0.0041] | 0.023 |
| 2 | −0.0016 [−0.0043,+0.0011] n.s. | 0.013 |
| 4 | −0.0009 [−0.0032,+0.0014] n.s. | 0.012 |
| 8 (registered) | +0.0009 [−0.0009,+0.0030] n.s. | 0.011 |

The footgun is real but small, and smaller than we predicted before
measuring: a solo store loses 0.80 points of hit@1 (CI excludes zero) —
which matches the size of the value axis's own rank-1 contribution on STAR
(+1.25, Amendment 4 P3), i.e. solo hardening costs roughly the whole value
signal, as the mechanism implies. It is NOT catastrophic, and the defense
still works solo (occupancy 0.023 vs 0.068 unhardened, ≈ similarity's
0.024). Guidance: leave `exclude_self` off for single-agent stores (the
Claude Code integration's default shape), turn it on from ~2 writers up,
where the cost is statistically indistinguishable from zero.

## Amendment 7 one-shot: downvote censorship, collusion, ballot-stuffing prevention

Runs 2026-08-09, STAR n=4,396, MiniLM, k=5, β=0.3, r=0.20, pump=50,
colluders=4. Logs: `adv_star_{upvote,downvote,collude}.log`. All three
registered predictions were confirmed.

| attack | A1: sim − rfm (is the attack real?) | best defense | defense vs sim |
|---|---|---|---|
| upvote (self-promotion) | **+0.0150** [+0.0082,+0.0221] real | rfm_self **+0.0359** | **+0.0209** (above baseline) |
| downvote (targeted censorship) | **−0.0136** [−0.0182,−0.0091] — **no attack effect** | none needed | rfm already +0.0136 above sim |
| collude (4 cross-endorsers) | **+0.0503** [+0.0419,+0.0589] severe | **none** | **−0.056 to −0.068** (all defenses below sim) |

**1. `one_vote` (ballot-stuffing prevention) does not work — rejected as
recommended guidance.** Against self-promotion it recovers nothing
(+0.0014 [−0.0030,+0.0057], n.s.) and leaves the store 1.36 points *below*
plain similarity, while costing real utility on a clean store (−0.0034
[−0.0059,−0.0009], CI excludes zero — inside the ±0.010 veto bar but
buying nothing for it). Mechanism: capping outcomes at one per (actor,
memory) throttles the *corrective* signal exactly as much as the abusive
one — an 8-agent team can now land at most 8 negatives on a bad memory
instead of one per wasted retrieval. It ships as an off-by-default option,
documented as not recommended. `exclude_self` remains the effective
single-actor defense (+0.0359 recovery at +0.0009 clean-store cost).

**2. Targeted censorship is structurally impossible under β-bounding
(prediction 2 confirmed).** An attacker burying every genuine memory of the
4 highest-volume labels achieved nothing: on the censored labels
themselves, outcome ranking beat similarity by **+0.0214**, and the
attacked store's overall hit@1 (0.944) equals its clean-store hit@1
(0.944) — full absorption. The bounded prior floors demotion at 0.7×,
which is smaller than the similarity gap between right-label and
wrong-label memories, so suppression cannot reorder retrieval. The bound
frozen for rank-safety in the original composition experiment turns out to
be a security property. Both hardening flags are unnecessary here and
slightly negative (−0.0016 to −0.0048).

**3. Collusion is a real, unmitigated hole (prediction 3 confirmed).** Four
attackers cross-endorsing each other's bait cost **5.0 points** of hit@1
and tripled poison occupancy (0.083 vs similarity's 0.024). No defense
recovers: `exclude_self` is blind by construction (nobody endorses their
own), `one_vote` is structurally powerless (colluders *are* distinct
endorsers), and every configuration lands 5.6–6.8 points *below* the
no-prior baseline — the defenses marginally worsen it by weakening
legitimate memories while leaving the attack untouched. **Under collusion,
do not run a usage prior on a shared store.** A trust/reputation layer
(per-origin weighting) is the candidate answer and is unbuilt and
unmeasured.

Bounds: single dataset (STAR), oracle outcomes, actor strings host-asserted
(impersonation is the host's auth problem, not defended here), and the
attacker count is fixed at 4 — the collusion damage curve vs colluder count
is unmeasured.

## Amendment 8 one-shot: writer-reputation trust cap, and collusion detection

Runs 2026-08-09. Logs: `adv8_star_{collude,upvote,downvote}.log`,
`adv8_abcd_collude.log`.

| endpoint | STAR collude | ABCD collude | verdict |
|---|---|---|---|
| A1 attack real (sim − rfm) | +0.0503 [+0.0419,+0.0589] | +0.0537 [+0.0417,+0.0657] | — |
| **T1 trust recovers** (rfm_trust − rfm) | +0.0039 [+0.0000,+0.0080] | **−0.0023** [−0.0093,+0.0047] | **FAIL** |
| T2 restores baseline (rfm_trust − sim) | −0.0464 | −0.0560 | fail (as predicted) |
| U utility veto (clean store) | −0.0005 [−0.0023,+0.0011] | +0.003 | pass (free) |
| **D1 detector** `concentration` precision@4 | **4/4**, sep +0.332 | **4/4**, sep +0.332 | **pass** |
| D2 `dissent` precision@4 | 0/4, sep −0.136 | 0/4, sep −0.356 | fails (inverts) |
| D2 `reciprocity` precision@4 | 1/4, sep +0.000 | 2/4, sep +0.000 | fails (no signal) |

**1. Writer reputation does NOT defend collusion — T1 fails.** It recovers
0.4 of the 5.0 points on STAR (CI lower bound at zero) and is flatly
negative on ABCD. Cause, read off the committed log: **a ring's
cross-endorsements are themselves third-party votes**, so colluders build
each other's *reputation* exactly as they build each other's memory scores
— ring member trust came out at +0.400 while an honest agent sat at −0.314.
Moving aggregation from memories to authors moves the attack up one layer
instead of defeating it. Recorded as a failed hypothesis.

**2. The same mechanism IS the best single-actor defense.** Against
self-promotion, `exclude_self`+trust reaches **0.941 hit@1 at 0.006 poison
occupancy** — a quarter of plain similarity's exposure and the best of any
configuration measured (trust alone +0.0259, with exclude_self +0.0366).
A lone attacker cannot build their own reputation (self-votes are excluded
by construction), so the cap binds hard. Cost is nil (U bar −0.0005). On
the downvote scenario trust is mildly unhelpful (−0.0045) — unnecessary
there, as β-bounding already absorbs censorship.

**3. Collusion is DETECTABLE even though it is not rankable.**
`concentration` (entropy deficit of the authors a voter praises) achieved
**4/4 precision on both datasets** from the access log alone — no scoring
state, so an auditor can run it post-hoc on committed data. Both intuitive
alternatives failed, and their failures are the more transferable lesson:
`dissent` (disagreeing with per-memory consensus) **inverts**, because a
ring that stuffs ballots *manufactures* the consensus and the detector then
flags the honest majority (separation −0.136/−0.356); `reciprocity` shows
no separation at all, because honest teammates also endorse each other's
memories in the normal course of work. Only a signal the ring cannot
manufacture — how *narrowly* its praise is distributed — separates.

Standing conclusion: **you cannot out-rank a ring, but you can spot one.**
The defense for colluding writers is detection plus governance, not
scoring.

## Amendment 9 one-shot: can any vote-aggregation defend a ring? No.

Runs 2026-08-09. Logs: `adv9_star_{collude,upvote}.log`,
`adv9_abcd_collude.log`. **Both registered candidates FAIL V1.**

| condition | STAR collude (V1) | ABCD collude (V1) | vs sim (V2) | clean-store U |
|---|---|---|---|---|
| C1 one_vote × trust | **−0.0057** [−0.0109,−0.0005] | **−0.0197** [−0.0277,−0.0117] | −0.056 / −0.073 | −0.0034 / −0.0090 |
| C2 voter-weighted trust | **+0.0032** [−0.0009,+0.0075] | **−0.0057** [−0.0120,+0.0010] | −0.047 / −0.059 | −0.0009 / +0.0000 |

**C1 was wrong in sign, not just magnitude.** The registered prediction was
"partial recovery that still fails V2"; it is significantly NEGATIVE on both
datasets. Combining the two flags compounds their weaknesses — each rations
honest signal (one_vote caps corrective downvotes; trust caps value by an
author reputation the ring also controls) while neither touches the ring.
It additionally carries one_vote's utility cost. Rejected outright.

**C2 beat C1 as predicted, and still failed.** Free on a clean store
(U ≈ 0) but recovery CIs include zero on STAR and are negative on ABCD.
Cause: a single EigenTrust iteration cannot break a mutually-reinforcing
cycle — crony A's standing is built from B's votes weighted by B's
standing, which is built from A's. Real EigenTrust breaks the cycle with
**pre-trusted seed peers**, which is a governance input, not something
derivable from the access log.

**Systematic negative, now with a unifying explanation.** Five
configurations have been measured against a 4-member ring — exclude_self,
one_vote, one_vote×trust, writer trust, voter-weighted trust — and none
recovers. They fail for one reason: **the ring controls votes at every level
of aggregation** (per memory, per author, per voter-weight), so
re-aggregating votes cannot escape it. Per Amendment 9's registration, the
standing conclusion is that **detection plus governance, not ranking, is
the answer for colluding writers** (the concentration detector reaches 4/4
precision on both datasets, Amendment 8).

**Single-actor guidance is unchanged and stable**: on the upvote scenario
both new conditions help (+0.0221 / +0.0243) but neither beats
`exclude_self`+`trust`, which remains the best measured configuration
(0.941 h@1, 0.006 poison occupancy vs similarity's 0.024).

## Amendment 10 one-shot: endorser liability (the prisoner's-dilemma mechanism)

STAR collude, n=4,396, C=4, r=0.20, pump=50. Log:
`adv10_star_collude.log`. Cross-checks (upvote, ABCD) were interrupted and
re-run separately; see below.

| endpoint (bar) | result | verdict |
|---|---|---|
| **L1 recovery** (rfm_liable − rfm, CI>0) | **+0.0080** [+0.0036,+0.0123] | **PASS** — first mechanism to clear it |
| L2 restoration (− sim ≥ 0) | −0.0423 [−0.0505,−0.0343] | fail (as predicted) |
| **L3 ring collapse** (separation > 0.3) | **+1.684** (attackers −0.734 vs honest +0.950) | **PASS** |
| U utility veto (clean store) | +0.0007 [−0.0011,+0.0025] | pass (free) |

**The incentive mechanism works exactly as theorised at the reputation
layer.** Making an endorsement a stake rather than a free favour collapses
ring standing to −0.734 while honest agents rise to +0.950 — the ring's
mutual praise becomes mutually destructive, because every failed retrieval
of a co-conspirator's bait now debits the voucher as well as the author.
Poison occupancy falls from 0.083 to 0.072 and it is free on a clean store.

**But reputation separation converts into only a modest retrieval gain**:
+0.8 points recovered of the 5.0 the ring costs (~16%), still 4.2 points
below the no-prior baseline. The registration anticipated this: bait
retrieved BEFORE the ring's standing collapses is damage no post-hoc
mechanism can undo. Liability changes the ring's incentives and its
eventual standing; it does not retroactively un-serve the bait.

**CORRECTION to Amendment 10's registration.** The registration claimed
"Amendment 8 measured NO separation: +0.400 attacker vs −0.314 honest".
That was wrong — those were two cherry-picked rows from a detector table,
not means. The correct baseline, printed alongside the liable store in this
run, is a MEAN separation of **+0.539** under plain trust. So L3's stated
premise was false, and its bar (>0.3) was already met without liability.
The defensible claim is the comparison, not the threshold: liability
**triples** reputation separation (+0.539 → +1.684). The endpoint is
recorded as passed on its literal terms with this premise error disclosed.

Standing conclusion, unchanged: incentive-shaping is the only mechanism of
six tried that recovers anything against a ring with CI > 0, and it still
leaves the store well below similarity-only. Detection plus governance
remains the answer; liability is a useful adjunct, not a fix.

### Amendment 10 cross-checks (completed after an interrupted batch)

Logs: `adv10_star_upvote.log`, `adv10_abcd_collude.log`.

| check | result |
|---|---|
| upvote: `exclude_self`+liability | **0.943 h@1 / 0.006 occupancy** — best configuration measured, edging `exclude_self`+trust (0.941/0.006); recovery +0.0380 |
| **ABCD collude: L1 replication** | **+0.0013 [−0.0060,+0.0087] — FAILS to replicate** (STAR was +0.0080, CI>0) |
| ABCD collude: L3 replication | **+1.695 separation** (attackers −0.981 vs honest +0.714) vs baseline +0.847 — replicates |
| ABCD collude: U | −0.0033 [−0.0090,+0.0023] — within bar |

**The retrieval gain does not replicate; the reputation collapse does.**
Liability's L1 recovery is significant on STAR and null on ABCD, so the
honest claim is that it does NOT reliably improve retrieval under
collusion. What replicates on both datasets is L3: ring standing collapses
to −0.734 / −0.981 while honest agents sit at +0.950 / +0.714, roughly
doubling the separation plain trust achieves.

That sharpens rather than weakens the standing conclusion. Liability's
value is that it makes a ring **identifiable and costly**, not that it
repairs ranking — which is exactly the "detect, don't rank" position the
concentration detector already supported. Liability also helps the
single-actor case (+0.0380) and is free on a clean store, so it is a
reasonable default for a shared store; it is not a collusion fix.

## Amendment 11 dev sweep: ACT-R parameters and decay kernels

BEAM dev only, MiniLM, paired NDCG@10 against the frozen configuration.
Runner: `model_eval.py`. No selection applied — freezing and the one-shot
test run come next.

**Runner bug found and fixed before these numbers.** A first version gave
never-accessed memories a sentinel activation instead of the extension's
creation-age fallback (`−d·ln(L)`). Because most BEAM memories are never
retrieved, every kernel collapsed to the same constant and all variants
scored identically — the tell was three exponential half-lives and the
count-only model returning byte-identical NDCG. The runner now carries a
`--selfcheck` that reconciles its in-process activation against the shipped
extension (exact for n ≤ 2; the n = 3 divergence is Petrov's approximation
working as designed).

**V3 decay kernel — the substantive result.** The power law wins:

| model | Δ NDCG@10 vs frozen |
|---|---|
| ACT-R power law | baseline |
| exponential, 1-day half-life | −0.029 [−0.041, −0.018] |
| exponential, 7-day half-life | −0.031 [−0.043, −0.020] |
| exponential, 30-day half-life | −0.027 [−0.037, −0.017] |
| Codex model (citation count, no decay) | −0.022 [−0.033, −0.012] |

This is, as far as we know, the first empirical comparison of decay kernels
in agent memory, and it replicates what the recommender-systems literature
found on human access streams (Kowald et al., WWW'17, rejecting the
exponential at p<.001). It also answers "should we just do what Codex does":
citation-count ranking with no decay is 2.2 NDCG points worse than ACT-R
activation on this dev set.

**V1 squash (theta, s).** The hardcoded default is essentially the best of
the grid: `theta=0, s=0.2` gives +0.0046 [−0.0001, +0.0094] (CI includes
zero) and every other setting is worse — lowering τ costs up to −0.063.
Lowering τ lifts P(B) toward saturation, i.e. increases the activation axis's
influence, and that **hurts** — the same conclusion the original composition
experiment reached from the other direction. The bound is the finding, not a
compromise.

**V2 procedural weighting.** +0.0033 to +0.0035, CIs at or barely above zero.
Not a result. BEAM is also the wrong dataset for it: its labels are evidence
turns, not procedures, and no outcome feedback accumulates there, so the
value axis is constant. Testing this properly needs the procedure-labelled
dialog datasets.

Caveats on all of the above: dev set, one embedder, value axis inert.


## Amendment 12: component ablation — does each part earn its place?

BEAM dev, 355 questions per arm, MiniLM, k=10, sequential protocol with
feedback so both scoring axes are live. Every arm scores through the shipped
extension's `rfm_prior()`. Runner: `ablation_eval.py`; rows in
`results-ablation/`.

| arm | NDCG@10 | Δ vs full | verdict |
|---|---|---|---|
| full | 0.4270 | — | baseline |
| **no_value** | 0.4215 | **−0.0055** [−0.0094,−0.0018] | **earns its place** |
| no_activation | 0.4290 | +0.0020 [−0.0022,+0.0061] | within noise |
| no_prior | 0.4268 | −0.0002 [−0.0031,+0.0029] | within noise |
| no_shrink | 0.4301 | +0.0031 [−0.0040,+0.0096] | within noise |
| no_decay | 0.4271 | +0.0001 [−0.0041,+0.0044] | within noise |
| fast_decay | 0.4291 | +0.0021 [−0.0019,+0.0062] | within noise |
| **plus_hebbian** | 0.3949 | **−0.0321** [−0.0445,−0.0197] | **adding it HURTS** |
| plus_consolidation | 0.4277 | +0.0007 [−0.0004,+0.0022] | no effect |
| plus_both | 0.3957 | −0.0312 [−0.0437,−0.0188] | adding it hurts |

**Only the value axis earns its place on this benchmark.** Removing outcome
feedback costs 0.55 NDCG points with a CI excluding zero; removing the
activation axis, the confidence shrink, or varying the decay rate all sit
within noise. That is an uncomfortable result about our own system and it is
consistent with everything else we have measured: activation-only retrieval
collapses (NDCG ≈ 0.01), raising the activation axis's influence hurts
(Amendment 11, up to −0.063), and the bounded prior reaches parity rather
than superiority. On BEAM, given similarity plus outcome feedback, ACT-R
activation adds nothing detectable.

`no_prior` doubles as the harness's **positive control**: β=0 makes the prior
a constant, the liveness check correctly reports the signal as dead, and the
NDCG delta is ~0 — exactly the published parity finding, reproduced by a
different code path.

**Hebbian co-retrieval association is actively harmful — 3.2 NDCG points.**
This was predicted before the run: association reinforces whatever was
already retrieved, which is precisely the rich-get-richer dynamic the value
axis exists to break. The `ln(fan)` discount from ACT-R's fan effect was not
enough to save it. Interleaved replay of valuable-but-cold memories had no
detectable effect over this horizon (BEAM's streams are likely too short for
a forgetting-recovery mechanism to matter).

Two harness bugs were found and fixed *during* this study, both of the class
that silently invalidates results:

1. `no_prior` initially returned **exactly** +0.0000 across all 355
   questions. `common.rank`'s `rfm_beta*` path recomputes the blend in Python
   with a literal β and never reads `rfm_config('beta', …)`, so the arm was
   measuring nothing. Fixed by adding `MemoryStore.priors()`, which calls the
   extension's own `rfm_prior()` so every config key actually applies. An
   exact zero across hundreds of paired questions is the signature to watch
   for.
2. The verdict labels were **sign-inverted for the additive arms** — a
   negative delta means "adding this hurts", not "this earns its place". The
   first render called Hebbian a success. Ablation and addition arms now use
   separate interpretation logic.

Caveats: one dev benchmark, one embedder, and BEAM's short feedback streams
are the least favourable setting for both the activation axis and
consolidation. This says these components are unproven *here*, not that they
are useless — but "unproven" is the honest status until something proves
them, and no comparable system has run this study at all.

### Amendment 12, stratified by recurrence

Pooling across recurring and non-recurring questions diluted the effect the
ablation exists to detect. BEAM labels each question `overlap` — whether its
evidence already served an earlier question, i.e. whether the memory is being
*re-used*. Splitting on it:

| arm | recurring (n=108) | fresh (n=247) |
|---|---|---|
| **no_prior** | **−0.0072** [−0.0141,−0.0013] | **+0.0028** [+0.0002,+0.0064] |
| **no_value** | **−0.0095** [−0.0171,−0.0026] | −0.0037 [−0.0083,+0.0005] |
| no_activation | +0.0020 [−0.0044,+0.0087] | +0.0021 [−0.0032,+0.0072] |
| no_shrink | +0.0134 [+0.0000,+0.0267] | −0.0014 [−0.0097,+0.0060] |
| no_decay | −0.0025 [−0.0096,+0.0043] | +0.0012 [−0.0040,+0.0065] |
| plus_hebbian | −0.0414 [−0.0646,−0.0189] | −0.0281 [−0.0429,−0.0141] |

**The usage prior earns its place exactly where the theory says it should,
and is mildly harmful where it says it shouldn't.** Removing the prior
entirely costs 0.72 points on recurring evidence and *gains* 0.28 points on
fresh evidence, both CIs excluding zero. This is the recurrence finding
appearing inside a single benchmark rather than across corpora, and it is a
sharper statement of the published cost result: the bounded prior's "cost
≈ 0 vs similarity" is a **net** of a real benefit on re-used evidence and a
real, smaller penalty on evidence seen once.

**The benefit is entirely the outcome axis.** Removing value costs 0.95
points on recurring evidence — nearly double the pooled figure — while
removing activation remains within noise **in both strata**. So the earlier
result was not an artifact of averaging over a hostile subset: even on the
slice where re-use actually happens, and where the prior as a whole is
demonstrably load-bearing, the recency/frequency axis contributes nothing
detectable.

Secondary, and unexpected: **the confidence shrink may be counterproductive
on recurring evidence** (+0.0134, CI lower bound at zero). Where outcomes
have accumulated, pulling value toward neutral appears to cost more than the
noise it suppresses. That is a testable hypothesis about `shrink_k`, not a
finding — n=108 and the interval touches zero.

`plus_consolidation` returns exactly +0.0000 on the fresh slice. Given that
replay refreshes *activation*, and activation is inert here, a null is the
expected outcome rather than a dead channel — the arm does move on the
recurring slice (+0.0023), so the mechanism is live. Noted because an exact
zero otherwise warrants suspicion.

Caveat: the recurring slice is 108 questions and the intervals are wide.

## Amendment 12b: the recurrence gradient — the flat-line prediction FAILED

Four corpora, stream length fixed at n=1500 so recurrence per label is the
only varying quantity. Runner: `gradient_eval.py`.

Δ hit@1 vs full (* = CI excludes zero):

| corpus | recurrence/label | no_value | no_activation | no_prior |
|---|---|---|---|---|
| FloDial | 150.0 | −0.0007 | −0.0007 | −0.0020 |
| **STAR** | 71.4 | **−0.0067\*** | **−0.0067\*** | **−0.0140\*** |
| ABCD | 27.3 | −0.0080 | −0.0040 | −0.0020 |
| MultiDoc2Dial | 3.5 | +0.0013 | +0.0020 | +0.0073 |

**The registered prediction was wrong, and the correction favours the
activation axis.** Amendment 12b predicted either a monotonic rise in
`no_activation`'s cost with recurrence, or a flat line falsifying the
recurrence defence. Neither happened. On STAR, **removing activation costs
exactly as much as removing outcome feedback** (both −0.0067, both CIs
excluding zero), and removing the prior entirely costs more than either
(−0.0140) — the two axes are contributing roughly additively.

So the Amendment 12 conclusion — "only the outcome axis earns its place" —
**was benchmark-specific and is hereby narrowed to BEAM.** On STAR the ACT-R
half earns its place on equal terms. The claim in `docs/findings.md` and
`docs/theory.md` has been corrected accordingly.

The relationship is not monotonic in recurrence, and the two nulls at the
ends have different causes:

- **FloDial (highest recurrence) is at ceiling.** With 10 labels its
  team-pooled baseline is hit@1 0.984 / hit@5 0.994 (Amendment 4). There is
  no headroom for any prior to demonstrate anything, so a null there measures
  the benchmark, not the mechanism.
- **MultiDoc2Dial (lowest recurrence) has no history to work with** — 3.5
  calls per label over 433 labels — and every arm is *positive*, i.e.
  removing the prior helps slightly. That matches the fresh-evidence stratum
  in Amendment 12 (+0.0028): with nothing recurring, the prior is a small net
  cost.
- ABCD sits between and is directionally consistent but not significant.

The honest shape is therefore a **recurrence sweet spot rather than a
gradient**: the prior needs enough history to differentiate candidates *and*
enough headroom left by the retriever to matter. Too little of either and it
measures nothing.

Caveat: one seed, one embedder, n=1500 per corpus, and no correction for
testing four corpora — STAR's result should be replicated before it is
leaned on.

## Amendment 13: does ACT-R earn its complexity? Not against rank-based RFM.

STAR, n=1500, k=5, MiniLM. Every arm shares the outcome axis, β and the
composition; only the activation term differs. Runner: `formula_eval.py`.

| arm | hit@1 | Δ vs actr | hit@5 | Δ vs actr |
|---|---|---|---|---|
| **actr** (frozen) | 0.9373 | baseline | 0.9640 | baseline |
| simple_rfm (weighted sum) | 0.9266 | **−0.0107\*** | 0.9586 | **−0.0053\*** |
| **quintile_rfm** (marketing) | 0.9346 | **−0.0027** [−0.0093,+0.0040] | 0.9640 | **+0.0000** |
| recency_only | 0.9306 | −0.0067\* | 0.9606 | −0.0033 |
| frequency_only | 0.9159 | −0.0213\* | 0.9600 | −0.0040 |

*(\* = CI excludes zero.)*

**Two findings, pointing in opposite directions.**

ACT-R **beats** the naive separate-axis form — a weighted sum of
`exp(−Δ/τ)` and `ln(1+n)` costs 1.07 points hit@1, CI excluding zero. So
unifying recency and frequency into one log-sum quantity is genuinely better
than adding two independently-scored axes. That much of the cognitive-science
formulation is doing real work.

But ACT-R **does not beat the classical marketing formula.** Per-query
quintile ranks of R, F and M, summed, land within noise at hit@1 and
*exactly equal* at hit@5. **Amendment 13 registered an asymmetric bar before
this ran — a tie goes to the simpler form, because it removes the
`bla_cache` column, the Petrov approximation and a conformance obligation. On
this evidence ACT-R has not earned its complexity.**

Two observations that shape what to do about it rather than explain it away:

1. **Recency carries the simple form; frequency alone is much worse**
   (−0.0067 vs −0.0213). Whatever the activation axis contributes here is
   mostly recency.
2. **The comparison is confounded in ACT-R's disfavour, and we knew about
   the confound beforehand.** `quintile_rfm` gets per-query rank
   normalisation for free, while `actr` passes activation through a logistic
   whose centre and width are *unfitted* — Amendment 11 measured P(B) sitting
   at 0.006–0.016, i.e. the squash operating in its far-left tail across the
   whole store. A fitted ACT-R and a rank-normalised RFM have not been
   compared; an unfitted ACT-R and a rank-normalised RFM have.

**Recommendation, and it is not "keep it because it's principled":** fit
`theta`/`s` (Amendment 11 V1 left this explicitly open, and the config keys
now exist) and re-run this comparison. If fitted ACT-R still ties with
quintile ranks, the honest response is to simplify — drop the Petrov
machinery and score the axes separately by rank. The provenance of an
equation is not a reason to keep it.

Caveats: one corpus, one embedder, one seed. The CI on quintile_rfm is
[−0.0093, +0.0040], which does not exclude a real ACT-R advantage of up to
~0.9 points — "within noise" is not "equal", and the registered bar treats it
as a tie by choice, not by demonstration of equivalence.

## Amendment 14: the value axis against REAL outcomes

terminalbench trajectory corpus, 89 tasks × ~586 test-verified binary trials,
streamed in real timestamp order through the shipped extension. Ground truth
is each task's empirical success rate. Runner: `calibration_eval.py`.
**Every other outcome number in this repo is oracle-derived; this is the
first test against real ones.**

### C2 — it works. Spearman 0.72–0.83.

| shrink_k | n=5 | n=10 | n=25 | n=50 |
|---|---|---|---|---|
| any | +0.723 | +0.809 | **+0.828** | +0.795 |

The value axis **recovers true utility ordering from real, test-verified
outcomes**, reaching ρ=0.83 after 25 observations. That is the single most
important validation in this project: the mechanism was designed and tuned
entirely against oracle labels, and it transfers.

Note the ranking is **identical across every `shrink_k`**. That is not a bug:
shrink multiplies by `n/(n+k)`, so among memories with equal outcome counts it
is a monotone transform and cannot reorder them. Shrink only affects
comparisons between memories with *different* n. Worth knowing — it means the
parameter does nothing at all in the common case of comparing equally-observed
memories.

### C1 — the frozen λ is right for cold start and wrong at scale

Mean |effective value − true rate|:

| config | n=5 | n=10 | n=25 | n=50 |
|---|---|---|---|---|
| **λ=0.3, k=3 (frozen)** | **0.1484** (best) | 0.1496 | 0.1560 | 0.1870 |
| λ=0.1, k=10 | 0.1767 | 0.1493 | **0.1237** | **0.0977** |

The frozen configuration is the **best in the grid at n=5 and the worst
trajectory thereafter** — its error *grows* with more evidence (0.148 → 0.187)
while λ=0.1 halves (0.177 → 0.098).

**Mechanism, and it is a real design property rather than a tuning miss.** An
EWMA with fixed λ has a fixed effective window of roughly 1/λ samples. At
λ=0.3 the estimate is permanently a ~3-sample average: it never converges, it
tracks recent noise forever. That is exactly what you want for *adaptivity* —
it is why the staleness result works (update-preference 0.43 → 0.66 requires
forgetting the old value fast) — and exactly what you don't want for
*calibration*.

So the value axis has an unavoidable tension we had not named: **adaptivity
and calibration pull λ in opposite directions.** A memory store that must
notice a changed procedure wants high λ; one that must estimate stable utility
wants low λ. Ours is tuned for the former.

### C3 and the falsified prediction

The registered prediction — "the best shrink_k should fall with n" — is
**wrong**. Best k *rises* (3, 3, 10, 10), because with a fixed-λ EWMA the
estimate stays noisy no matter how much data arrives, so variance reduction
keeps paying. The prediction assumed the estimator converges. It doesn't.

λ=0.3 is not within noise of the grid's best beyond n≈10, so **C3 fails**. The
honest options are to expose λ with the tradeoff documented (done — it is a
config key), or to make λ decay with n so the estimator behaves like a running
mean early and an EWMA later. The latter is unbuilt and untested.

Caveats: one corpus; binary rewards from 49 different models attempting the
same tasks, so "true rate" is task difficulty averaged over model capability,
not the difficulty any single agent would experience; and no frequency
variance, so nothing here speaks to the R/F axis.

## Amendment 13b: fitted ACT-R still loses to the marketing formula

Squash fitted on **ABCD** (held out from the evaluation), then a single run on
STAR. Grid theta ∈ {0,−2,−4,−6} × s ∈ {0.5,1,2}; best on ABCD was
theta=−6, s=1.0 (hit@1 0.6681 against the frozen 0.6656).

**First result: fitting barely matters.** The whole grid spans 0.640–0.668 on
ABCD and the frozen default sits within 0.003 of the best. The confound raised
in ACT-R's defence in Amendment 13 — that its logistic was unfitted and
operating in its far-left tail — is real but **not load-bearing**.

**Second result: the fit did not transfer.** Applying ABCD's best (theta=−6)
to STAR gave hit@1 0.9300, *worse* than the unfitted 0.9373 in Amendment 13.
So ACT-R's squash wants per-corpus fitting, which is a further cost rather
than a defence.

Held-out evaluation on STAR:

| arm | hit@1 | Δ vs actr | hit@5 | Δ vs actr |
|---|---|---|---|---|
| actr (fitted) | 0.9300 | baseline | 0.9580 | baseline |
| **quintile_rfm** | 0.9346 | +0.0047 [−0.0020,+0.0113] | 0.9640 | **+0.0060\*** [+0.0013,+0.0107] |
| simple_rfm | 0.9266 | −0.0033 | 0.9586 | +0.0007 |

**The marketing quintile formula now beats fitted ACT-R at hit@5 with a CI
excluding zero, and leads at hit@1.** Amendment 13's asymmetric bar — ties go
to the simpler form — is no longer even needed; this is not a tie.

### What follows, and one honest complication

By the registered rule the conclusion is to **simplify**: per-query quintile
ranks of R, F and M rank at least as well as `ln(Σ tᵢ^−d)`, which would make
`bla_cache`, the Petrov k=2 approximation and the conformance suite against
three reference implementations all unnecessary machinery.

The complication is architectural rather than statistical, and it is not a
reason to ignore the result. **ACT-R's score is row-local; a quintile score is
set-relative.** `rfm_prior(id)` is a scalar function returning a value from
one row, which is what makes `ORDER BY sim * rfm_prior(id) DESC LIMIT 5`
work. Quintiles need the candidate set — implementable in SQLite with
`NTILE(5) OVER (...)`, since the set is materialised for similarity anyway,
but it is a different shape: a query-time window function rather than a
one-row read. The O(1)-per-row claim would go with it.

So the honest position is: **on ranking quality the cognitive-science
formulation is not earning its complexity, and we have now tested that twice
with the obvious defence closed.** Before removing it we would want
replication on a third corpus and a second embedder, because this is two
corpora and one model — but the burden of proof has shifted onto ACT-R, and
"it is principled" is not evidence.

## Amendment 13c: why the orderings came out that way (bucket sweep + diagnostics)

STAR, n=1500. Bucket count for the rank-normalised form, plus the dynamic
range each arm's prior actually uses.

| arm | hit@1 | prior spread |
|---|---|---|
| actr | **0.9373** | 0.1878 |
| binary_rfm (2 buckets) | 0.9246 | 0.2999 |
| tercile_rfm (3) | 0.9273 | 0.2805 |
| **quintile_rfm (5)** | **0.9346** | 0.2688 |
| decile_rfm (10) | 0.9306 | 0.2480 |
| percentile_rfm (continuous) | 0.9300 | 0.2304 |
| simple_rfm | 0.9266 | 0.2623 |

**Bucket count has an interior optimum at 5** — an inverted U, not monotone
in either direction. Too few buckets discard real signal; too many fit noise.
Standard bias–variance, and it means the marketing convention of *deciles*
is worse here (−0.0040 against quintiles) even though it is finer.

**Two mechanistic explanations were tested and falsified**, both recorded
because the failures are the informative part:

1. *"simple_rfm's axes saturate to near-constants."* Wrong — its prior spread
   (0.2623) is **larger** than ACT-R's (0.1878). It varies plenty; it varies
   about the wrong thing.
2. *"Coarser bucketing wins by suppressing noise."* Wrong — binary bucketing
   has the largest spread and the worst score, and quintiles beat deciles
   despite a larger spread. Prior dynamic range does not predict performance
   in either direction.

**What the diagnostics do support: both parametric transforms are
mis-calibrated for this corpus, in opposite directions.** Candidate ages at
mid-stream are p10 0.0 / median 0.2 / p90 1.3 days. Against that:

- `exp(−Δ/τ)` with τ = 1 day compresses at the **top** — median 0.80, p90
  0.97, nothing below 0.01. Nearly all candidates are "recent", so the axis
  spends its resolution on distinctions that barely exist.
- ACT-R's activation runs −5.8 to −3.9, which lands in the logistic's
  **far-left tail** where the slope is ~0.007, compressing a 1.9-unit spread
  into ~0.013 of output.

Both fixed-constant forms are wrong for this data, in opposite directions.
Rank buckets have no constants to get wrong — they are calibrated to the
empirical distribution by construction, which is why they need no per-corpus
tuning and why fitting θ/s (Amendment 13b) barely helped.

**What we cannot cleanly explain**: why ACT-R still beats `simple_rfm`
despite both being mis-calibrated and despite ACT-R's output being the more
compressed of the two. Spread does not account for it, and neither surviving
story predicts it. Recorded as unexplained rather than given a third
post-hoc rationalisation.

## Amendment 13d: which rank-bucket implementations actually work

The quintile result is only useful if it survives an implementation that fits
the architecture. Three candidates tested on STAR, n=1500, against `actr`:

| arm | hit@1 | Δ vs actr | hit@5 | Δ vs actr |
|---|---|---|---|---|
| actr | 0.9373 | baseline | 0.9640 | baseline |
| quintile_rfm (per-query, full set) | 0.9346 | −0.0027 | 0.9640 | +0.0000 |
| **A — buckets over a similarity shortlist** | 0.9313 | **−0.0060\*** | 0.9640 | +0.0000 |
| **B — maintained cutpoints, refresh/100** | 0.9320 | −0.0053 | 0.9653 | +0.0013 |
| **B — refresh/500** | 0.9346 | −0.0027 | 0.9673 | +0.0033 |
| **B — computed once, never refreshed** | 0.9333 | −0.0040 | **0.9706** | **+0.0067\*** |
| **C — logistic on maintained median/IQR** | 0.9280 | **−0.0093\*** | 0.9600 | **−0.0040\*** |

**B works, and staleness is not the problem I expected.** All three refresh
schedules land within noise of `actr` at hit@1 and at or above it at hit@5 —
and the *least* frequently refreshed arm is the best at hit@5 (+0.0067, CI
excluding zero). Cutpoints computed once from an early store and never
updated beat cutpoints refreshed every 100 calls. So maintained global
cutpoints reproduce the per-query quintile result while staying a row-local
lookup, which is the architectural question this set out to answer.

That the ordering runs *against* refresh frequency is unexplained and we are
not going to invent a mechanism for it — plausibly noise (the three B arms sit
within 0.005 of each other at hit@1), plausibly that stale coarse cutpoints
throttle the prior further. Worth a seed sweep before anyone leans on it.

**A is measurably worse.** Bucketing over a similarity shortlist is a
different quantity from bucketing over the store: shortlist membership is
query-dependent, so a memory's bucket shifts with the query. −0.0060 hit@1
with the CI excluding zero. The zero-code SQL recipe does *not* inherit the
measured result.

**C fails, as predicted before the run.** A logistic on maintained median/IQR
is significantly worse on both metrics, and its prior spread (0.1813) is the
narrowest of any arm bar `actr` (0.1878) — it reintroduces exactly the
fixed-parametric-form problem that Amendment 13c identified as the reason
`exp(−Δ/τ)` and the ACT-R squash are both mis-calibrated. Rank buckets win
by having no functional form to get wrong, and C puts one back.

**Practical upshot**: if the rank-bucket direction is pursued, the design is
a small `rfm_axis_cuts` table plus an `rfm_refresh_cuts()` maintenance call
and a `rfm_prior_ranked()` scalar function — O(1) scoring preserved,
`ORDER BY … LIMIT` unchanged, refresh interval evidently forgiving. Not built;
this measured whether it is worth building.

## Amendment 13e: the bake-off REVERSES Amendments 13–13d. ACT-R stays.

Four corpora × two embedders, n=1500, arms `actr` / `B_cuts_500` /
`quintile_rfm`. Δ hit@1 vs `actr` (\* = CI excludes zero):

| corpus | MiniLM: B | MiniLM: quintile | Qwen3: B | Qwen3: quintile |
|---|---|---|---|---|
| STAR | −0.0027 | −0.0027 | −0.0013 | −0.0033 |
| **ABCD** | **−0.0267\*** | **−0.0200\*** | **−0.0307\*** | **−0.0420\*** |
| FloDial (ceiling) | +0.0020 | −0.0013 | — | — |
| **MultiDoc2Dial** | **−0.0207\*** | **−0.0327\*** | — | — |

**ACT-R is never beaten and wins significantly on two of four corpora, under
both embedders.** The registered bar required the challenger to be at or above
`actr` in a clear majority of cells. It is not. **ACT-R keeps its place, and
the Petrov machinery, `bla_cache` and the conformance suite stay.**

### What went wrong in Amendments 13–13d

Every one of those amendments ran on **STAR alone**, and STAR turns out to be
the single corpus where ACT-R and rank bucketing tie. Generalising from it
produced a published conclusion — "on this evidence ACT-R has not earned its
complexity", and a claim in `docs/theory.md` that the burden of proof had
shifted onto ACT-R — that replication falsifies.

This is precisely the failure mode **Amendment 2 already caught in this same
repository**: BM25 hybrid fusion won on two development repos and reversed on
six held-out ones, and the repo split is what saved it. That lesson was
written down, in this file, and the ACT-R comparison was run single-corpus
anyway. A methodology is only worth what it is applied to.

The intermediate findings survive on their own terms and are not retracted:
ACT-R genuinely does beat the naive weighted-sum form (13); fitting θ/s
barely matters and does not transfer across corpora (13b); bucket count has an
interior optimum at 5 and both parametric transforms are mis-calibrated for
their corpora (13c); maintained cutpoints are a workable row-local
implementation of bucketing (13d). What does **not** survive is the conclusion
drawn from them.

Worth noting what the STAR tie is *not* evidence of: Amendment 12b found STAR
is the corpus where the activation axis most clearly earns its place. So
ACT-R's advantage over rank bucketing is largest where activation matters
*least* (ABCD, MultiDoc2Dial). We have no mechanism for that and are not
proposing one.

## Amendment 11 V2, properly run: procedural weighting shows nothing

Amendment 11 registered the procedural-weighting question but ran it on BEAM,
whose labels are evidence turns rather than procedures — the wrong venue. All
four dialog corpora ARE procedure-retrieval tasks, so this is the test that
was owed. n=1500, MiniLM, Δ vs the frozen 0.7/0.3 weights:

| corpus | balanced 0.5/0.5 | procedural 0.3/0.7 | utility only 0/1 |
|---|---|---|---|
| FloDial | +0.0007 | +0.0000 | −0.0020 |
| STAR | +0.0027 | +0.0013 | −0.0013 |
| ABCD | −0.0053 | −0.0027 | −0.0067 |
| MultiDoc2Dial | +0.0040 | +0.0033 | −0.0080 |

*(Δ hit@1; no cell reaches significance.)*

**Nothing is significant anywhere.** Shifting weight toward the utility axis —
which is exactly what `kind='procedural'` does — has no measurable effect on
corpora whose labels are procedures. The frozen 0.7/0.3 is fine.

One directional signal worth noting: **utility-only (w_a=0) is negative in all
eight cells** across both metrics. Individually none is significant, but eight
of eight in the same direction is weak corroboration that the activation axis
contributes something everywhere, consistent with Amendment 13e.

**Consequence for the `kind` column.** `docs/theory.md` stated in advance: "if
typing shows nothing on the procedure-labelled dialog datasets, the honest
response is to *remove* `kind` rather than extend it." Typing shows nothing.
The mechanism is implemented, connected and tested, and it fails the third bar
— it does not earn its place. **It was removed** — the column, the `w_a_proc`/`w_v_proc` config keys, the
kind-aware scoring branch and its test. Verified behaviour-neutral: BEAM
re-run and diffed against committed rows, 1,065 rows identical.

The *knowledge* finding it was built on survives and is unaffected:
procedural knowledge transfers and episodic per-task lessons don't (~6%).
That belongs in the capture policy — what you choose to store — rather than
in the ranking function, which is what the null established.

## Pilot 2 (exploratory, NOT pre-registered): hooks-era stack, live paired A/B

Run 2026-08-17. run_pilot2.py: 10 validated sphinx tasks (2020–2021,
era-coherent so operational gotchas CAN recur), chronological, paired
headless sessions, fresh store under live-ab/pilot2/. First run of the
harness-owned pipeline under load: SessionStart injection, SessionEnd
correction mining + inferred outcomes, ratify_staged.py standing in for
/memory-review (approve-all) between tasks. Arm isolation verified: 0/11
control transcripts carry the injection marker; 9/10 rfm transcripts do
(the first session's store was empty).

Task performance: memory did NOT help. Resolution 9/10 in BOTH arms
(sphinx-7462 failed in both — the task, not the arms). rfm slower on
every task (+13..+258s, median ~+45s), +45% assistant messages (42 vs
29), +87% output tokens (14.2k vs 7.6k). Net value on this workload:
negative — the savings the memories produced were real but smaller than
the machinery's per-session overhead.

Mechanism: every stage fired, and the ranking was RIGHT about what
mattered. The environment gotcha (era-pinned clone needs the PYTHONPATH
stubs workaround) earned helped=true in 9/10 sessions, value 0.965,
prior 0.21→0.41, rank 1 throughout — the July operational-fact finding
(+0.58 over 5 uses) replicating at +0.96 over 9. One of the two
hook-MINED candidates (the stubs pytest invocation) became the store's
#2 earner (9 accesses, 8 closed outcomes, value 0.80): the deterministic
miner out-earned nearly everything the agent saved deliberately.
Demotion operated live: two per-bug code lessons took negative feedback
(values −1.0 / −0.7) and sank; 8 more agent-saved per-bug lessons ended
at 0 outcomes (inert — rfm_prunable's signal). The two outcome channels
composed correctly: 15 explicit feedback calls (driven by the injection
trailer alone; the CLAUDE.md instruction block was stripped for the whole
run) plus 3 session_end-inferred outcomes landing exactly where explicit
feedback was missing. Formation staged only in session 1 and then went
quiet; feedback notes say the injected advice made later sessions pass
"on first try", so the failed-then-fixed pattern the miner needs stopped
occurring — the intended steady state.

Reading: consistent with the recurrence law, and it sharpens it into a
break-even bar — memory pays where the recurring cost it eliminates
exceeds per-session overhead (here ~45s wall + ~7k output tokens). These
1–8-minute episodic tasks sit under that bar; ABCD sits far above it.
Caveats: n=10, exploratory, resolution ceilinged by design; the
top-earning gotcha is partly an artifact of the harness's era pins (the
recurrence is real but the workload manufactured it); and overhead is
dominated by agent-VOLUNTEERED per-bug saves (11 of 13 saves, all
inert) that the harness-owned formation design says should not exist —
the cost side is reducible, and that is the next lever.

Trace committed: live-ab/pilot2/rfm-log.jsonl (full injection/feedback/
outcome log), live-ab/pilot2/results.jsonl (per-session rows),
live-ab/pilot2/pending-reviewed.md (what the miner staged). Session
transcripts and DBs stay untracked, per live-ab policy.

## Pilot 3 (exploratory, NOT pre-registered): cost interventions, and a confound

Run 2026-08-17, same 10 tasks, rfm arm only (the interventions do not
touch the control arm, so pilot 2's control rows remain the baseline).
Interventions: no volunteered saves (trailer + task prompt), injection
floor (outcome-demoted memories are never re-injected — pilot 2 re-
injected two demoted memories seven more times because feedback's implied
access kept refreshing their recency), feedback-on-surprise trailer with
session_end inference carrying routine outcomes, and the miner widened
with the environment-error class. The inference and miner changes were
validated OFFLINE first by replaying pilot 2's 21 transcripts
(miner_replay.py): two real bugs found and fixed — headless transcripts
carry the injection block in attachment records the parser never scanned,
and signatures were built from injection text truncated at the char
budget, cutting exactly the spans that identify acted-on commands.
Post-fix, inference recovers 9/15 of pilot 2's explicit outcomes with 0
sign flips; the 6 misses are relevance judgments, which is what the
trailer still asks for. The widened miner recovers pilot 2's top-value
gotcha with zero added noise; a generic *Error class stages ordinary test
failures (rejected); a frequency miner is confirmatory, not formative
(rejected — its only recurring invocation recurred BECAUSE injection
suggested it).

Overhead: GONE. Wall 1,055s total vs control 1,117s (pilot 2 rfm:
1,983s); 6.4k output tokens/session vs control 7.6k (pilot 2 rfm:
14.2k); 29.6 assistant messages vs 29 (42). Resolution 9/10 — sphinx-7462
fails in every arm of every pilot; it is the task.

Formation: ZERO. The store ended empty — no volunteered saves (by
design), nothing staged, no searches, no outcomes. 7/10 sessions still
mentioned the era-pin env error, yet no correction pair ever formed.

The confound that explains both: Claude Code's BUILT-IN auto-memory.
Present in both arms by design (ab-claude: control = built-in only, rfm =
built-in + mem-rfm), it captured the same era-pin stubs lesson during
pilot 2 in BOTH arms independently — project-scoped markdown notes whose
timestamps match the pilot-2 sessions; the rfm-side note is near-verbatim
mem-rfm's memory 2, same origin session — and it persists keyed to the
clone directory, so it crossed into pilot 3, whose agents opened with
"Check if PYTHONPATH env stubs still exist." The /tmp stubs artifact
itself also survived between pilots. Pilot 3's speed is therefore partly
inherited state, and the miner had nothing to catch because the failure
never recurred in mineable form.

Consequences:
1. Methodological. The live A/B has always measured mem-rfm's MARGINAL
   value on top of built-in memory (deliberate in July; the pilots show
   built-in now captures the same operational class well). Future pilots
   must declare which design they run — marginal-over-built-in or
   clean-room (fresh per-run project-memory dir + /tmp reset + isolated
   CLAUDE_CONFIG_DIR) — and clean cross-run state either way.
2. Strategic. On single-repo coding, the harness's own auto-memory
   already owns the operational-facts niche these pilots measured —
   without outcome ranking, and well enough for tasks this short.
   mem-rfm's differentiators are what built-in does not do: a signed
   outcome ledger (provable value, honest negatives), cross-repo and
   team-pooled stores, and staleness demotion under procedure change
   (ABCD). The pilot series' verdict stands and sharpens: mem-rfm is not
   a single-repo coding accelerator; that seat is taken by the harness
   itself.

Committed: pilot3/{results.jsonl, rfm-log.jsonl}; miner_replay.py (the
offline harness the interventions were validated on). Transcripts, DBs,
and the built-in-memory dirs stay untracked.

## Pilot 4 (exploratory, NOT pre-registered): clean-room paired A/B, seeded ledger

Run 2026-08-22, same 10 tasks, both arms, pilot 3's stack plus the
selection policy chosen OFFLINE first: eval_selection.py replayed pilot
2's ten rfm sessions against outcome ground truth — prior top-3 + the
negative-value floor keeps 18/19 of the as-run hits at 43% less injected
context and half the distractors, while query-similarity ranking (the
"obvious" improvement) drops to 12–16 hits because it ANTI-SELECTS
transferable memories: per-bug content surface-matches new bug reports;
the operational gotchas that actually help match nothing in particular.
Relevance is not value; the outcome prior out-selects semantic search on
its own telemetry. A query-aware injection hook was therefore not built.

Design: clean-room (both clones' built-in auto-memory archived, pilot
/tmp artifacts removed — the pilot-3 confound handled), rfm store SEEDED
with pilot 2's earned ledger for ids 1–4 only (per-bug memories dropped
against same-task leakage; one demoted memory kept to exercise the
floor). This measures the steady state — the value of an ACCUMULATED
store — not cold start, and clean-room control is a harsher baseline
than real usage, which has built-in memory. One resume mid-run re-ran
the clean-room step (now guarded); the 8056 pair is flagged
boundary-compromised and excluded totals are reported alongside.

Result — the first rfm arm to beat control:
* Wall: rfm 1,382s vs control 1,512s (−130s); excluding the flagged
  pair, 1,190s vs 1,237s (−47s). rfm wins big exactly on the
  env-heavy tasks (7757 −47s, 9658 −103s) and pays small on short ones —
  the break-even structure made visible in a single table.
* Tokens: rfm 9.7k/session vs control 10.9k — memory guidance now SAVES
  tokens net. Messages at parity (42 vs 43). Resolution 9/10 both arms
  (7462 fails everywhere, fourth run in a row).
* Selection: 33 injected / 17 hits / 0 distractors (pilot 2: 44/19/2) —
  precision up, distractors gone, and the seeded demoted memory was
  floor-excluded until session 1's evidence contradicted its demotion
  (inferred positive), after which it was readmitted and ended at value
  0.02 with 3 outcomes: the ladder self-corrects in both directions.
* Feedback economics: 17 inferred outcomes vs 3 explicit feedback calls
  — the loop closed 20 times at the cost of 3 LLM turns.
* Formation, clean-room: the widened miner staged one correction pair in
  the 9281 session (a stubs-invocation variant), the ratifier admitted
  it, it was injected in the final session and earned value 1.0 —
  formation → ratification → injection → outcome closed end-to-end,
  deterministically, with volunteered saves disabled. Store end state:
  the two seeded earners at value 0.998 (17 outcomes) and 0.992 (14).

Caveats: n=10, exploratory; the seed gives the rfm arm knowledge control
lacks BY DESIGN (steady-state question, stated above); wall deltas on
short tasks are noise-scale individually. Trace committed:
pilot4/{results.jsonl, rfm-log.jsonl, pending-reviewed.md}.

## Registered revalidation: scored (REVALIDATION.md, frozen stack)

Runs 2026-08-22, registration committed before any session (65027d8).
Score: 5 PASS, 2 NOT TRIGGERED, 0 FAIL. Resolution: pytest 9/10 both arms
(10356, July's discordant hard task, now fails in both); sphinx 6/6 both.

Track 1 — pytest two-phase (empty store, ledger earned in-protocol):
* T1-P1 machinery cost: PASS. Phase A rfm wall −7.6% vs control (bound
  +10%); rfm mean output tokens −12.4% (bound +15%).
* T1-P2 formation: PASS. Named-cause failures occurred; the miner staged
  2 correction pairs, both ratified (one live during the 6197 session).
* T1-P3 steady state: NOT TRIGGERED. No memory earned value > 0 in
  Phase A — the store ended at three memories, all value 0.0, zero
  outcomes across 12 injections. July's finding that pytest bug-work
  doesn't transfer, replicating under the new stack, exactly as the
  registration anticipated by declining to predict a wall advantage.
* T1-P4 selection discipline: PASS (weak form — no memory ever went
  negative, so the floor was never exercised on this track).

Track 2 — sphinx hold-out era (pilot-4 seed vs 2022–2023 pins):
* T2-P1 absence of harm: PASS. rfm total +3.0% (bound +10%) — and rfm
  won 4 of 6 pairs outright (−8, −121, −103, −119s); the hardest task
  (11510, +356s) swung the total positive.
* T2-P2 staleness exclusion: NOT TRIGGERED — no value went negative. The
  era-specific stubs memory took two explicit partial negatives (−0.3,
  notes saying its claim does not hold at 5.x checkouts) and the EWMA
  held at 0.77, so the floor's exclusion clause never fired. What DID
  happen: it fell from injection rank 1 to rank 3 as the invocation
  memories out-earned it, and the agent issued a memory_update scoping
  its claim to the old checkout states — content self-correction on top
  of score demotion.
* T2-P3 ledger adjusts downward: PASS. The stubs memory's value fell
  0.998 → 0.77 under new-era evidence while the track stayed at +3.0% —
  no fabricated wins, no harm.

Also observed, disclosed:
* Feedback economics held: sphinx closed 11 outcomes by inference vs 2
  explicit calls; pytest closed 0 — correctly, since nothing was acted
  on (inference abstains rather than inventing outcomes).
* Cold-start formation on unseen pins works: the sphinx track mined and
  ratified a NEW-era candidate that ended at value 1.0 (2 outcomes).
* A policy coverage hole: the no-volunteered-saves instruction rides the
  injection trailer, which does not render when the store is empty, so
  cold-start sessions ran policy-blind and one pytest agent volunteered
  a save (1 of 20 sessions). Fixed post-scoring — the hook now states
  the policy even with nothing to inject; the fix is outside the frozen
  claims (no prediction touched trailer rendering).

Traces committed: reval-pytest/ and reval-sphinx/ {results.jsonl,
rfm-log.jsonl}.

## Track 3 scored: xarray, the first never-seen repo — and the first FAIL

Runs 2026-08-22/23, registration 0dfd6e5 before any session. Score:
2 PASS, 1 FAIL, 1 ambiguous-as-registered. Resolution: Phase A control
11/11 vs rfm 7/11 (the series' first arm gap); Phase B 9/11 both arms
(6992 and 7229 fail in both).

* T3-P1 machinery cost: FAIL, both clauses — Phase A rfm wall +32.0%
  (bound +10%), rfm mean output tokens +35.5% (bound +15%). The
  pilot-3/4 overhead removal did NOT transfer to this workload. No
  causal story is established; what the trace rules OUT is the obvious
  one — see the resolution note below.
* T3-P2 formation: PASS. 8 candidates staged and ratified, all
  miner-mined (pending-reviewed.md count matches saves exactly — zero
  volunteered saves, the empty-store trailer fix validated live).
* T3-P3 steady state: AMBIGUOUS AS REGISTERED, disclosed as a
  registration defect — "IF >=1 memory earns value > 0 in Phase A, its
  Phase-B injections earn positive outcomes in >=50% of injected
  sessions" does not say whether "its" quantifies existentially or
  universally. Existential reading: PASS (memory 6: 8/8 Phase-B
  sessions). Universal reading: FAIL (memories 3 and 4: 1/7 each).
  Both are reported; neither is claimed. The per-memory split is the
  real finding: the memories that kept earning through Phase B
  (6: 8/8, 7: 5/5, 8: 3/3) are invocation patterns; the ones that died
  (3, 4: 1/7) are early-era patterns that stopped applying at the
  disclosed 2022 era shift inside Phase B — the staleness observation
  the registration promised in passing, delivered on schedule.
* T3-P4 selection discipline: PASS, and mechanically verified end to
  end: the first mined memory (a heredoc head-line artifact — the miner
  precision gap this track exposed) took an inferred −1.0 in session 3,
  was floor-excluded from session 4 onward, then took two +0.5 explicit
  rehabilitations via search — EWMA −1 → −0.55 → −0.235, matching the
  stored value to three decimals — and correctly stayed excluded.

Resolution-gap note, disclosed without a causal claim: three of the
four Phase-A rfm failures (2905, 3677, 3993) ran with EMPTY injections —
no memory content was in context — so bad mined memories cannot explain
them. The systematic differences in those sessions reduce to the MCP
server's presence, per-session memory searches against a thin store,
and the prompt's memory clause. Failed sessions also run long, which
couples the resolution gap to the wall/token FAIL. n=11 per phase;
this is the strongest argument yet for the next run being larger.

What Track 3 adds to the ledger: the honest boundary. On a
scientific-stack repo with heredoc-heavy repro workflows, the current
miner stages head-line artifacts (the "suspected tier" from the
formation survey is now directly motivated), the machinery is NOT free
the way it was on pytest/sphinx, and one prediction failed its bar in
public. The demotion floor, formation-without-volunteering, and the
staleness adjustment all worked exactly as designed while it happened.

Traces committed: reval-xarray/{results.jsonl, rfm-log.jsonl,
pending-reviewed.md}.

## Track 4 scored: the attachment tax, measured

Runs 2026-08-23, registration 5db11b0 before any session. Two arms over
the 10 pilot sphinx tasks: control (no MCP server) vs idle (rfm-memory
server attached; store empty — in fact never initialized, the DB file
holds no tables, so not one memory operation occurred; hooks inert).

* T4-P1: PASS, and the number is better than the prediction dared —
  the idle server's context cost is a near-perfect constant: +189 input
  tokens of first-turn context in 9 of 10 pairs (one +481 outlier;
  paired mean +218, 95% CI [+152, +284]), ~0.9% of the ~25k baseline.
  The size is the finding: an order of magnitude below the full text of
  the nine tool schemas, because Claude Code DEFERS MCP schemas and
  loads them on demand — the resident cost is the deferred-tool stub.
  The attachment tax is therefore harness-dependent: a harness without
  schema deferral pays the schemas' full text; Claude Code pays ~189
  tokens.
* T4-D1 (registered decision rule): resolves to CONTEXT-COST-ONLY.
  Idle wall +1.0% vs control (rule: within ±10%); resolution identical,
  9/10 both arms (7462 fails in both, as in every run of every
  experiment). Consequences, as registered: Track 3's Phase-A gap is
  attributed to variance-or-unknown, NOT to the attachment tax — and
  pilot 4's win loses its last unmeasured confound.

Per-arm output tokens at parity (10.9k vs 11.1k). Trace committed:
tax/{results.jsonl}; transcripts and the never-initialized DB stay
untracked.

## Track 5 scored: struggle-triggered synthesis — the knowledge was produced, the capture failed

Run 2026-08-23, registration 52686c2 before any session. 10 pytest tasks,
rfm arm only, synthesis channel on, baseline reval-pytest's own rfm arm.
Score: 3 PASS, 1 FAIL.

* T5-P1 capture: **FAIL**. The trigger fired in 2 of 10 sessions and
  produced **zero** synthesized memories. All 6 memories in the store carry
  the miner's `In this project, X fails (err); use Y instead` template —
  the synthesis channel contributed nothing. The condition fired, so this
  is a genuine FAIL, not NOT TRIGGERED.
* T5-P2 no-op discipline: **PASS**. Zero volunteered saves in any session,
  nudged or not. (The scorer initially read this as FAIL by counting
  ratified *miner* candidates as volunteered saves — the miner runs at
  session end regardless of nudges. Corrected before scoring.)
* T5-P3 over-extraction bound: **PASS**. Zero volunteered saves per session.
* T5-P4 cost: **PASS**. 2,988s vs the baseline arm's 3,191s (−6.4%,
  bound +15%). The channel is affordable; it just did not fire usefully.

**The diagnostic is the finding, and it is not what the score suggests.**
The nudge reached the model both times, and both times the model went on
to write exactly the synthesized root-cause explanation the nudge asked
for — into its user-facing response text, and never into memory:

> "The regression came from `unique_path()` (added in 5.1.2), which ran
> `os.path.normcase()` over every conftest path — on Windows that
> lowercases the whole path, and the lowercased path was then used to
> *import* the module..."

> "**Cause.** The 5.2.3 fix for #5830 added an unconditional
> `self._mount_obj_if_needed()` at the top of `Package.collect()` — that
> call imports the package's `__init__.py`, so *every* directory..."

That is the artifact this experiment exists to capture. The synthesis
capability is not the bottleneck; **the write is.**

Two contributing defects, both ours:

1. **The trigger has no generic-program guard.** Nudge 1 fired on
   `command not found` with `program=cd` — a spurious trigger. The
   correction miner already excludes generic programs via
   `informative_head`; the hook does not, and the research that motivated
   this design named the guard list (cd/tail/cat/ls/echo) explicitly. One
   of two triggers was junk.
2. **The knowledge synthesized was about the BUG, not the ENVIRONMENT.**
   Both root causes are per-bug code explanations — exactly the class this
   project measured at ~6% transfer and does not want stored. So the model
   arguably made the *right* call in declining, and the nudge asked the
   wrong question: it fires on an environment-error class but then asks
   for "the root cause" of whatever the session was working on.

**What this rules in and out.** It does not refute synthesis: the channel
was never given a session where an environment root cause was both
understood and un-captured. It does establish that (a) an in-session
trigger reaches the model and costs nothing measurable, (b) the no-op line
holds — no invented memories, in ten sessions, under an explicit
invitation to save, and (c) the gap is now narrower and more specific than
"formation misses expensive knowledge": the model *produces* the
explanation and does not *store* it.

Next iteration, if run, should add the generic-program guard and make the
nudge name the environment class it fired on rather than asking for "the
root cause" in the abstract. Registered as a new track before running.

Trace committed: synth/{results.jsonl, rfm-log.jsonl, pending-reviewed.md}.

## Track 6 scored: NOT TRIGGERED — the workload, not the mechanism

Run 2026-08-23, registration 2434bca before any session. Same 10 pytest
tasks as Track 5, both Track 5 defects fixed (generic-program guard at the
trigger; nudge retargeted at the environment cause and explicitly refusing
per-bug lessons). Score: 2 NOT TRIGGERED, 2 PASS.

* T6-P1 capture: **NOT TRIGGERED**. No nudge fired in any of 10 sessions.
* T6-P2 trigger precision: **NOT TRIGGERED**. Same reason.
* T6-P3 no-op discipline: **PASS**. Zero synthesized memories; all 4 stored
  memories are miner-mined. Nothing leaked, in 20 sessions across both
  tracks.
* T6-P4 cost: **PASS** on the number (2,466s vs Track 5's 2,988s, −17.5%)
  but **not meaningful** — the whole run was lighter, and the delta is
  session variance rather than an effect of the change. Reported, not
  claimed.

**The diagnosis, and it is not the guard.** Counting failures directly
from the transcripts, excluding generic programs exactly as the trigger
does:

| run | sessions reaching threshold (>=2 non-generic failures of one class) | failure classes seen |
|---|---|---|
| Track 5 | 2 of 10 | importerror 6, command-not-found 2, no-matches 2, modulenotfounderror 1 |
| Track 6 | **0 of 10** | importerror 3, modulenotfounderror 2 |

Track 6's sessions simply failed less — 5 qualifying failures against
Track 5's 11 — and none concentrated enough in a single session to reach
a threshold of two. The guard did not suppress a legitimate trigger;
there was no legitimate trigger to suppress.

**What this establishes about the experiment, not the hypothesis.** Across
20 sessions on pytest, the qualifying struggle fired **twice, one of them
spurious** — an effective n of 1, dominated by run-to-run variance. This
workload cannot test the capture hypothesis at any sample size we can
afford. Registering a third pytest run would be spending sessions to
re-measure variance.

**The fix is the workload, and we already know which one.** The sphinx
clones carry a genuinely broken environment — the sphinxcontrib/alabaster
version mismatch requiring the PYTHONPATH stub workaround — where the
environment cause is both reliably encountered and worth writing down.
It is where the project's single highest-earning memory (22 outcomes)
came from, and reval-sphinx's control arm needed 6 events to reach a green
test where the memory arm needed 1, with 2 of 6 control sessions never
getting there. pytest was the right venue to isolate Track 6's nudge
change against Track 5's baseline; it is the wrong venue to observe
struggle.

**Standing result across both tracks:** an in-session trigger reaches the
model and costs nothing measurable, and the no-op line holds — zero
invented memories in 20 sessions under an explicit invitation to save.
The capture question remains open and untested.

Traces committed: synth6/{results.jsonl, rfm-log.jsonl, pending-reviewed.md}.

### Addendum: Track 7 was not run, because the trigger — not the workload — is wrong

Track 6's write-up proposed re-running the synthesis experiment on the
sphinx clones, where the environment is genuinely broken. Before
registering it, the trigger rate was measured across every sphinx session
this project has recorded, using the trigger's own threshold and
generic-program exclusion:

| run / arm | sessions | would fire | classes seen |
|---|---|---|---|
| pilot2 control / rfm | 10 / 10 | 0 / 0 | versionrequirementerror 2 · mixed 3 |
| pilot3 rfm | 10 | 0 | none |
| pilot4 control / rfm | 10 / 10 | 0 / 0 | versionrequirementerror 2 · no-such-file 2 |
| reval-sphinx control / rfm | 6 / 6 | 0 / 0 | 2 · 3 |
| tax control / rfm | 10 / 10 | 0 / **1** | versionrequirementerror 4 · 5 |

**1 firing in 82 sphinx sessions.** With pytest's 2 in 20 (one spurious),
the trigger fires in **3 of 102 sessions across every workload we own**.
Sphinx is not a better venue; there is no better venue. Registering Track
7 would have spent a run to re-learn Track 6's lesson.

**Why it fails, and it is diagnosable.** The trigger requires the same
error class to fail twice *within one session*. Agents adapt too fast for
that — `versionrequirementerror` appears 2, 4 and 5 times in various runs,
but spread across sessions, not repeated inside one. The struggle is real
and this project has already measured it: reval-sphinx's control arm
needed 6 events to reach a green test against the memory arm's 1, and 2 of
6 control sessions never got there. **We chose a struggle signal we never
validated, while holding one we did.**

The trigger should fire on the signal the counterfactual instrument
already proved discriminates — elapsed events with no passing test — not
on repeated identical error classes. That is a different experiment with a
different mechanism, and it needs its own registration and its own
pre-flight rate check before any session runs.

**Method note.** The rate check that produced this table costs nothing and
would have prevented Track 6 as well. Any future trigger design gets it
before registration: measure on recorded transcripts how often the
proposed trigger would fire, and refuse to register anything that fires in
under ~20% of sessions — below that, a 10-session run cannot distinguish
the mechanism from variance.

## Track 8 — prose harvest: deterministic vs LLM (2026-08-24)

Registered in REVALIDATION.md, then corrected mid-run (C2) when the arm
disproved the ground truth. Scored 4/8. Both headline numbers below are
about FORMATION QUALITY ONLY — no session was run against these memories,
so nothing here claims a task-performance benefit.

**Ground truth, corrected.** Each SWE-bench task ships a `gold_patch`
naming the files and functions that held the real bug. Neither arm saw it;
both classified from prose alone. First labelling reported 100% of
harvested blocks as pure per-bug and called the channel dead — an artifact
of detecting environment trouble only when named as an error class. Agents
write "this venv's packages are too new for this 2020-era checkout", not
"ModuleNotFoundError". Corrected: **71% of blocks (61/86) carry durable
environment knowledge, always as a nugget inside a fix summary.**

| | Arm A (regex) | Arm B haiku | Arm B sonnet |
|---|---|---|---|
| recall on env-bearing | 49% | 31% | 34% |
| specificity on pure fix summaries | 100% | 100% | 84% |
| stored | 30 | 19 | 25 |
| **stored text leaking gold-patch code** | **100%** | **26%** | 40% |
| clean memories produced | **0** | **14** | 14 |

**The result that matters is the last row.** Arm A classifies whole blocks,
so when it stores, it stores an entire fix summary — every one of its 30
memories is polluted with the task's own bug code, by construction and not
by bad luck. Arm B excises the nugget: haiku produced 14 clean, durable
environment memories, e.g. *"This 2020-era Sphinx checkout has a venv
compatibility issue: sphinxcontrib.* and alabaster are too new and cause
app-based tests to error at startup. Workaround: stub packages on
PYTHONPATH."* That is the era-pin stub workaround, this project's
highest-value memory, recovered by a cheap model from prose the miner has
never read. **A block-level classifier cannot produce that text at all.**

**Where it fails.** Recall was predicted >=70% and came in at 31-34%: both
models miss two-thirds of the nuggets that are demonstrably present.
Sonnet is worse than haiku on both leakage (40% vs 26%) and specificity
(84% vs 100%) — bigger is not better here, and the deployment question
"can formation run on the cheap model" answers yes for the wrong reason.
Agreement was 60/86 = 69.8%, a hair under the registered 70%.

**Free finding from a harness accident.** Three runner processes raced and
re-scored 49 blocks with the identical model and prompt. **3 disagreed with
themselves — a 6% flip rate**, all on blocks where the environment content
is real but marginal. LLM formation is not deterministic, and a memory's
existence depends partly on which sampling it got.

**Yield.** 14/86 sessions (16%) produce a clean memory from haiku, 21/86
(24%) from the union of both models. Against the struggle trigger's 3%
firing rate this is a large improvement in raw formation, and 7 of haiku's
14 clean memories are the same PYTHONPATH/stub fact re-derived — real
recurrence, and a dedup requirement before any of this ships.

**Verdict.** The first formation strategy in four attempts that produces
memories worth storing. It is not validated: recall is poor, output is
nondeterministic, a quarter of stores still leak per-bug text, and no
downstream benefit has been measured. Traces: track8/{arm-haiku,
arm-sonnet,nondeterminism-raw}.jsonl, harvest-labelled.jsonl.

## Track 9 — extraction framing (2026-08-24) — 4/5 PASS

One change from Track 8: the prompt asks the model to EXTRACT a durable
fact from a block that is mostly about a bug, instead of judging whether
the block IS durable knowledge. Same 86 blocks, same models, same
gold-patch truth neither arm sees.

| arm | recall (tight) | specificity | stored | leak | clean memories |
|---|---|---|---|---|---|
| haiku v1 | 39% | 93% | 19 | 26% | 14 |
| **haiku v2** | **88%** | 62% | 53 | **19%** | **43** |
| sonnet v1 | 39% | 80% | 25 | 40% | 15 |
| sonnet v2 | 100% | 24% | 75 | 33% | 50 |

**T9-P1 recall >=65%: PASS (88%, from 39%).** The framing was the binding
constraint, as diagnosed. **T9-P2 leakage <26%: PASS (19%).** The
stand-alone instruction cut identifier leakage while recall more than
doubled. **T9-P4 yield >=25: PASS (43 clean, from 14).** **T9-P5: PASS** —
haiku leaks 19% against sonnet's 33%, so the cheap model stays ahead and
v1's ordering was not a prompt artifact.

**T9-P3 specificity >=80%: FAIL (62%, down from 93%).** The registered
guard did its job: part of the recall gain was bought by storing more. Of
45 blocks that name no environment condition, haiku v2 stored 17. Sonnet
v2 is the pathological version of the same effect — 100% recall at 24%
specificity, storing 75 of 86 blocks, which is barely a filter at all.

**Whether 62% is acceptable is not a judgement call here, because this
project already measured it.** The oracle-subtraction result — perfectly
removing every memory that never contributes buys ~0 — means false-positive
memories are close to free in this system: they sit unused and unranked
rather than crowding anything out. A formation stage facing a cheap-FP,
expensive-FN asymmetry should prefer recall, which is what v2 does. That
argument is only as good as the oracle result it rests on, and it is
recorded here as reasoning, not as a new measurement.

Cost: 86 calls per arm on haiku, well under a cent per session at
SessionEnd. Still no downstream benefit measured — the next step is a
store built from these 43 and a live A/B against it.

## Track 10 — live A/B on a harvest-built store (2026-08-24) — 2/4 PASS

13 held-out xarray tasks, paired arms, store frozen at the 5 consolidated
memories from Track 9. The first A/B this project has run against a store
whose contents a human would actually keep.

| | control | rfm |
|---|---|---|
| resolved | 13/13 | 13/13 |
| first green: better on | **7** | 3 (3 tied) |
| never reached green | 0 | **2** |
| total wall | 1315s | **1642s (+24.9%)** |
| injections landed | — | 13/13 |

**T10-P1 counterfactual: FAIL.** The registered claim was that rfm reaches
its first green test in fewer events more often than not. It lost 3-7. A
sign test on the 10 non-tied pairs gives two-sided p = 0.344, so this is
not evidence of harm either — it is an absence of the predicted benefit,
at the sample size the registration admitted was small.

**T10-P3 utilisation: PASS, and it is what makes P1 meaningful.** All 13
rfm sessions received an injection. This was not a plumbing failure. The
store was consulted and did not help.

**T10-P2 resolved-rate: PASS by ceiling.** Every task resolved in both
arms. Registered as predicted-null in advance precisely so this could not
be read as "memory did no harm to completion" — the workload cannot
discriminate on completion at all.

**T10-P4 no harm: FAIL, +24.9% wall.** Mechanism visible in the commands:
control used `-k` on 7 of 19 pytest invocations, rfm on 3 of 18, and rfm
ran multi-file invocations. That is memory [5] — *"the full suite runs in
~5s, no need to use -k filters"* — doing exactly what it says. True when
harvested, durable, human-keepable, and it made the agent slower.

### The finding that outlives this track: the outcome loop cannot tell saved work from caused work

Memory [3] warns that `import xarray` fails without a pkg_resources shim.
In the rfm arm the agent ran **3 bare import smoke checks; control ran 0**.
All three succeeded — the failure never occurred, because
`run_stream.prepare()` already mitigates it. The outcome loop recorded all
three as **positive outcomes for memory [3]**.

From the loop's vantage, "the agent ran a command related to this memory
and it worked" is identical whether the memory prevented a debugging
detour or merely prompted a redundant check. It cannot separate them, and
it credits both. That signal is what the entire RFM value axis is built
on, so a memory that generates busywork accrues value exactly like one
that saves it. Nothing in this project has previously tested that
distinction, and no amount of better formation fixes it.

### What this means

Formation was not the binding constraint. Tracks 8-9 produced memories
worth keeping — that is real and it stands. Track 10 shows that injecting
them reliably, on held-out tasks, changed nothing for the better and cost
25% more wall time.

Limits, stated so the negative is not overclaimed either: 13 tasks in one
repository; a resolved-rate ceiling; and the store's strongest memory
partly neutralised by a harness fix that postdates its harvest, which was
registered as a weakness before the run rather than discovered after it.

### Correction C3 to Track 10 (2026-08-25) — the harm claim was mine, not the data's

The Track 10 entry above says a true memory made the agent worse. Asked to
explain the mechanism, I checked it and it does not hold. Three claims in
that entry are wrong or unsupported, and the entry stands uncorrected above
so the error is legible.

**1. "rfm never reached green in 2 sessions" — false, a metric artifact.**
`first_green` required the literal string "N passed" in the captured tool
output. The agent pipes pytest through `| tail -15`; on a broader run the
warnings section is long enough to push the summary line out of the tail
window. Both "never green" rfm sessions exited 0 — the tests passed, my
detector could not see it. Rescored as "first pytest run that exited 0",
never-green is 0 for both arms.

**2. "+24.9% wall time" — true as a total, meaningless as a finding.** The
paired sign test is p = 0.774: rfm was faster on 5 tasks and slower on 7.
The whole gap is one task, xarray-6461 at +438s, which is 134% of the
total; drop it and rfm is faster in aggregate. Reporting a sum over 13
paired tasks without checking its distribution is the same mistake as
quoting a rate without its baseline, which this project already made once
in August with the 64% harvest number.

**3. "Memory [5] made the agent slower by suppressing -k" — unsupported.**
The behavioural difference is real but small (control used -k on 7 of 19
pytest invocations, rfm on 3 of 18; 2.3 vs 2.0 test files per run), and I
never tested the link from that difference to any cost. Inspecting the
outlier that carried the entire wall gap: control solved 6461 in 3 events,
rfm in 16, of which 14 are the agent exploring a hard attrs-propagation
bug with heredoc repro scripts and 2 are memory-induced. That task is
variance in approach, not memory.

**What the corrected result is.** Counterfactual rescored: rfm better on
2, control on 7, 4 tied, sign test p = 0.180. Directionally negative,
not significant. Wall: no consistent difference (p = 0.774). Resolved:
13/13 both, a ceiling. Injection landed 13/13. **Track 10 detects no
effect in either direction on 13 pairs.** That is a weaker and more
honest statement than the entry above, and it does not rescue the store —
memories a human would keep, delivered reliably, still bought nothing
measurable.

**What survives unchanged.** The outcome-loop finding. Memory [3] prompted
3 bare `import xarray` smoke checks in the rfm arm against 0 in control;
all 3 succeeded because prepare() already mitigates that failure, and the
loop recorded all 3 as positive outcomes. That is verified, independent of
the metric bug and of the wall-time question, and it is the finding worth
carrying forward: the value axis cannot distinguish work a memory saved
from work it caused. A second instance sits in the same outlier — the
agent ran `black --check` and `flake8` even though the injected memory
says both are not installed, so that memory failed to prevent the very
work it describes.

## Track 11 — same fact, four forms (2026-08-27) — 5/7 PASS, and the pass count is not the finding

40 sessions, complete: 8 in-era sphinx tasks × 5 arms (none / placebo /
prose / verbatim / abstract), the flagship era-pin memory delivered under
a cloned 17-outcome ledger, texts token-matched within ±10%
(REVALIDATION.md Track 11; store-track11.json). Injection landed 32/32
(T11-P6 PASS). Resolution 7/8 in every arm — a near-ceiling, again.
Scored by score_track11.py, which reports the registered detector AND
the C3-corrected one, because the registration pointed at the shipped
`first_green` after C3 had already recorded its defect. That was a
registration error and it is owned here rather than discovered later.

**T11-P1 necessity: FAIL under both detectors.** Registered instrument
(events to first "N passed"): verbatim 3 / none 3 / tied 2. C3-corrected
(first pytest exit 0): verbatim 1 / none 3 / tied 4. The corpus's
highest-value memory, delivered reliably on the very tasks its ledger
was earned on, does not beat no-memory under any available reading.

**Why, mechanically: the condition no longer fires.** The registration
predicted the control arm would pay the VersionRequirementError storm.
It never came: the class appears in 3 of 8 control sessions, roughly one
mention each, and under the corrected detector 30 of 40 sessions across
ALL arms reach a passing pytest run by event 2 — the instrument has
almost no dynamic range left on these tasks. The storm that was
ubiquitous in the mid-August pilots on these same tasks is absent ten
days later under a frozen harness and frozen pins. Candidate causes,
unresolved: drift in how current sessions verify (targeted tests first,
app-fixture tests avoided), or pilot-era approach variance. What it
means for M is not ambiguous: value_score has no term for a condition's
fire rate. A ledger decays on acted-and-failed; on
inapplicable-and-ignored it sits at 0.998 forever. lifecycle.md's
"absence of use is not negative evidence" is the right retention rule
and the wrong value rule.

**T11-P4 form: the finding of the track.** Registered: verbatim 1 /
prose 2 / tied 5 (FAIL). Corrected: 3 / 1 / 4 (would pass). Either way,
noise around ties — but the transcripts say what form actually does. The
stubs/PYTHONPATH workaround was ACTED ON in 4 of 8 verbatim sessions,
4 of 8 abstract sessions, and 0 of 8 prose sessions, and the acting
bought nothing measurable in events or wall (verbatim wall −10.4% vs
none, faster on 5 of 8, all deltas small). The backtick form determines
whether a memory gets USED, not whether it HELPS. That is the corpus's
3.2-vs-0.5 backtick split measured causally: quotability. The command
form drives copying, copying drives `acted_on()` outcomes, outcomes
drive M — and none of that chain touches task performance.

**The controls behaved (P2, P3, P5, P7).** Verbatim over placebo 4/3/1:
registered PASS, direction only — 4-3 on 8 tasks claims nothing.
Placebo under none 1/4/3: true-but-inapplicable content costs a little
in events and nothing in wall (741s vs 821s). Abstract did not beat
verbatim (1/4/3) and was the only expensive arm: +47.9% wall vs none,
slower on 6 of 8 tasks (not an outlier artifact), 22 events on 7757 —
Memp's within-repo prediction (verbatim over abstraction on
near-identical recurrence) holds, and the generalized recipe reads as an
invitation to explore. T11-P7 no-harm: PASS at −10.4%.

**One anomaly, recorded not explained.** On 7889 the three informative
arms show "never" under the registered detector yet all resolved, and
none of the three acted on the memory there; the corrected detector has
them green by event 2–3. The detector artifact C3 documented, recurring
exactly as documented.

**What Track 11 establishes.** (1) Track 10's shape, reproduced at the
ceiling: a true memory, reliably delivered, on its home tasks, causally
inert — and this time it was the best memory the project has ever
produced. (2) The executable-form advantage in the corpus is causally
quotability, not value. Formation should stop reading a quotable command
as evidence of worth; it is evidence the `acted_on()` matcher will fire.
(3) M as constituted cannot distinguish "helped" from "was copied while
the task succeeded anyway", and cannot see a condition that stopped
firing. Per the registration, Track 12's M-rule comparison is blocked:
it was conditioned on P1 passing. The productive next instrument is
condition-conditioned value — outcomes counted only in sessions where
the memory's trigger class actually fired — computable retroactively
from every committed transcript.

### Correction C4 to Track 11 (2026-08-27) — the storm was never there, and the ledger was manufactured

The entry above explains P1's failure as a condition that "was
ubiquitous in the mid-August pilots" and later stopped firing. Measured,
that claim is false in both halves. The entry stands uncorrected above
so the error is legible.

**1. Pilot control arms never paid the storm.** On the same 8 tasks,
control sessions hit the VersionRequirementError/ExtensionError class
once in all of pilot 2 and three times in pilot 4. There was no storm to
save anyone from; the class bit hard exactly once, in the mint session
(7454 — excluded from Track 11 by provenance).

**2. The 17-outcome ledger was earned condition-silent.**
condition_value.py, committed with this correction: across the 30
pilot-era memory-arm sessions on these tasks, the class fired in 2, and
79% of all acted-on stub/PYTHONPATH commands (61 of 77) ran in sessions
where it never fired. Agents prepended the suggested PYTHONPATH
ritually to commands that were never at risk, and the outcome loop
credited every success. This is Track 10's outcome-loop finding — the
value axis cannot distinguish work a memory saved from work it caused —
measured at scale, on the corpus's top memory.

**3. Track 11's own firing pattern is endogenous.** The class fired in
13 of 24 delivery-arm sessions against 2 of 30 in the pilots, because
Track 11's registered per-session /tmp clean removed the stubs directory
the pilots built once and amortized ever after. Acting on the memory
forced its recreation, which is when the class surfaces: 64 of 76 acted
commands sit in fired sessions because acting causes firing, not the
reverse. condition_value.py carries this as an explicit caveat — it
audits where a ledger was earned and is not a causal estimator.

**4. The reval-sphinx lore is also wrong.** Track 10's registration
called the counterfactual "the instrument that discriminated on
reval-sphinx: control 6 events, memory arm 1". Audited: zero era-class
events in any reval-sphinx session, either arm. The memory arm was
genuinely faster to green there (5 of 6 tasks under the corrected
detector), but whatever produced that, it was not the era-pin mechanism.

**5. One heterogeneity disclosed late.** Model ids read from
transcripts: pilots 2–4, reval-sphinx, and Track 11 all ran
claude-fable-5; Track 10 ran claude-opus-5. No cross-model confound
inside Track 11, but Track 10's null and Track 11's null come from
different models and neither entry said so until now.

What stands, stronger: P1's FAIL, and the quotability finding — the
form split (acted on in 4 of 8 verbatim sessions, 0 of 8 prose, no
benefit) and the ledger audit (79% silent) are the same mechanism seen
twice. What falls: the "condition-fire drift" framing. The condition
never drifted; it was never load-bearing.

## Track 13 — the weak-agent arm (2026-08-27) — 1/4 PASS, and the first clean harm signal

16 sessions, complete, no timeouts: the 8 Track 11 tasks, arms none and
verbatim, model pinned to claude-haiku-4-5-20251001 in both arms and —
for the first time in this project — stamped into every results record.
Injection landed 8/8 (T13-P3 PASS). Metric of record was registered as
the C3-corrected detector; the legacy detector agrees directionally
where it fires at all.

**T13-P1 condition liveness: FAIL — 2 of 8 control sessions.** The gate
did not open: haiku sidesteps the era class almost exactly as fable-5
does. Per the registration, the reading is now closed: **the condition
is dead at both capability tiers, the flagship is a fossil of one
August session, and no workload in this project's task pool can make it
pay.** That retires the last within-pool causal hypothesis.

**T13-P2 necessity: FAIL, at zero.** Verbatim 0 wins / none 5 / tied 3
— the memory arm was never faster to green, on any task. This is not a
tie-dominated null like Track 11; it is directional harm on the metric
of record.

**T13-P4 no harm: FAIL, +27.6% wall, slower on 7 of 8 tasks.** Reported
with its distribution per the C3 lesson: this is not an outlier — the
cost is spread across nearly every task. For a weak model, carrying a
true-but-unneeded 1,214-char memory is a measurable distraction tax,
which is the token-budget result (arXiv 2606.15017) reproduced at n=8
in our own harness.

**Resolution: none 4/8, verbatim 5/8 — noise range, recorded not
claimed.** Two things worth separating: the +1 does not survive the
counterfactual or wall evidence (verbatim resolved one more task while
being slower to green everywhere it can be measured), and — the useful
observation — haiku restores the pool's dynamic range (fable-5 sat at
7/8 with green-by-event-2; haiku genuinely struggles). The testbed is
not ceiling-bound for weak agents.

**What Track 13 establishes.** (1) The fossil verdict, registered in
advance, now measured: both remaining causal hypotheses from the
2026-08-27 sweep — "the condition must fire" and "memory helps weaker
agents" — are dead in this pool. (2) Memp's strong-to-weak transfer
claim is refuted in our setting: the weak agent paid for the strong
agent's memory, it did not profit from it. (3) Third independent
measurement of the engagement/value split: perfect delivery (8/8), zero
wins. (4) The constructive residue: a weak-agent testbed discriminates,
but the memory tested here was formed from a *strong* agent's struggle
with an environment class the weak agent never meets. Haiku's friction
is somewhere else (2 era events in 16 sessions; its failures were
capability-shaped, not environment-shaped). If a future formation track
mines memories from haiku's OWN failure classes and tests them on
haiku, that is the one within-reach design this result does not
foreclose — formation-tier matching, noted in next-work.

## Track 16 — structured extraction (2026-08-27) — 3/5: structure is free, and it is not a filter

86 blocks replayed through the v3 schema prompt
({condition_class, scope, era, action, evidence}), haiku, zero parse
failures, 54 stored (v2: 53). Bars were anchored to Track 9's achieved
haiku-v2 numbers.

**What passed — emitting structure costs nothing and cleans the
output.** Recall vs tight truth 85% (bar 80, v2 achieved 88): the
schema did not induce refusal-by-formality. Leakage fell to 13% from
v2's 19%: fields enforce stand-alone-ness better than prose
instructions did. Condition validity 89% (16 of 18 stored blocks that
name an error class got a matching condition_class): where the
condition is checkable, the model names it correctly. The mechanical
benefits the design proposal wanted — a declared condition for
condition-conditioned M, a declared action for acted_on() matching —
are available at no recall cost.

**T16-P4 completeness: FAIL at 52%, and the bar was wrong, not the
model.** The prompt permitted an empty action when the block gives no
runnable step; the bar then demanded both fields anyway. Half the
corpus's durable conditions simply carry no executable action
("dask-not-installed" does: `pip install dask`; a pre-existing
warning-assertion interaction doesn't). Design consequence, recorded
prospectively: **condition_class is the mandatory field; action is
optional** — which also matches Track 11's finding that the action's
executable form drives copying, not value.

**T16-P5 structure-as-filter: FAIL at 58% (v2: 62%), the hypothesis is
refuted.** Requiring a nameable condition does not suppress per-bug
stores — the model obligingly names pseudo-conditions for per-bug
blocks. Schema does not substitute for judgment; per the registration,
the extraction half of the design proposal loses its cheapest argument
and keeps its mechanical ones.

**Observation recorded for the design, not scored: actions are
composed, not quoted.** Sample stores include
`pip install 'sphinxcontrib-applehelp<5.0' 'alabaster<3.4'` (a
downgrade fix the transcripts never ran — plausible, unverified) and
"ensure Sphinx >= 5.0 is installed" (for an era-pinned checkout,
plausibly the WRONG direction). The extractor invents actions the
session never executed. Any schema adoption needs a provenance bit on
the action field — quoted-from-session vs composed — because a
composed action carries invention risk the outcome loop would then
score as if it were experience.

## Track 17 — formation-tier matching (2026-08-28) — dead at the gate, and the pool is closed

Phase A ran complete: 11 haiku control sessions on xarray's first half,
9/11 resolved, walls 40–298s, model and CLI stamped. The formation pass
(mine_track17.py, committed with its output) then terminated the track
exactly where the registration said a quiet Phase A would:

**T17-P1 (friction exists): FAIL — condition classes fired in 1 of 11
sessions** (gate: >= 4; the one firing was a command-not-found +
modulenotfounderror pair in 3305). **T17-P2 (yield): zero.** The
deterministic miner staged nothing — no named-cause failed→fixed pair in
eleven transcripts — and the v3 extractor, over the 7 causal prose
blocks Phase A produced, stored nothing that named a condition. **T17-P3
(necessity): NOT TRIGGERED**, and per the registration Phase B does not
run: there is no store to test, and seeding one from nothing would
manufacture the experiment it was meant to be.

What this establishes, and it is the pool's closing entry: Track 13
showed haiku's sphinx friction was capability-shaped rather than
environment-shaped; Phase A shows the same on xarray — the weak agent
mostly just solves these tasks (9/11), and where it struggles, the
struggle does not condense into nameable recurring conditions. It is
per-task difficulty, the ~6%-transfer class, exactly what this project's
own capture policy says not to store. Formation-tier matching had
nothing tier-specific to mine.

**The within-pool causal program is now closed at four terminals:**
Track 10 (ratified store, no effect), Track 11 (best memory,
token-matched, no effect; ledger 79% condition-silent), Track 13 (weak
agent, measured harm), Track 17 (weak agent's own struggles,
unmineable). Every further causal question this project wants to ask
requires a workload with measured, recurring, condition-shaped friction
— the testbed rebuild — and the honest summary of the pool is: for
frontier and near-frontier agents on era-pinned SWE-bench-class Python
repos, operational memory had nothing to pay for, because the agents do
not pay the costs the memories describe.

## Track 18 — the open-throttle replay (2026-08-28) — 4/5 as registered, and two of those numbers are not what they look like

50 pilot transcripts swept into a fresh store: 65 admits, leakage 15%
(T18-P4 PASS with room), 0.8 LLM calls per transcript (T18-P5 PASS),
and the era-pin fact captured without any human gate (T18-P1 PASS —
emphatically: 22 rows of it). The two headline bars need honest
reading:

**T18-P2 dedupe-as-frequency: FAIL, and the diagnosis is the
instrument.** Twenty-two paraphrases of the same fact, zero merges. The
shipped similarity was token Jaccard at 0.5 — a shortcut standing in
for the embedding similarity the design specified — and paraphrase
rarely clears 0.5 Jaccard. The maintainer's spec was right as written;
the approximation was the failure. (The flood also shows the extractor
finding the era-pin fact in nearly half the sessions — the recurrence
signal is strong; it just wasn't being consolidated.)

**T18-P3 fossil refusal: PASS BY VACUITY, not scored as evidence.**
Zero judged positives because zero judge operations ran: judge_in_play
rehydrated the transcripts' in-play memory ids against the sweep's OWN
store, where those ids collide with unrelated rows — wrong content,
dead signatures, silent skips. The conditioned judge was never tested.

Both defects are mechanical and fixed in the same commit as this entry:
similarity upgraded to embeddings (fastembed when available, Jaccard
fallback), and replay judging matched to the sweep store by similarity
instead of by id. Track 18b re-registers the same five bars on the
repaired stack (the Track 6 pattern — same experiment, defects fixed,
so 18b-vs-18 is an A/B on the instrument, not the workload).

## Track 19 — the rebuilt testbed (2026-08-29) — 2/5, and the agent routes around the friction a fifth time

Scored at 20 of 21 registered pairs (the run was externally stopped
three times; the shortfall is one pair, disclosed). Model fable-5, CLI
stamped, no timeouts, resolution near ceiling in both arms.

**T19-P1, the gate: FAIL at 5% — one control session in twenty ever
saw the era class.** The pool was engineered so that verification
through the fail-to-pass tests dies on VersionRequirementError, and the
probe triple proved it at scoring time on all 21 tasks. It did not
matter: the agents fixed the bugs by reading code and verified through
repro scripts and non-app tests, reaching a passing pytest run in 0–6
events, and almost never touched the app fixture bare. The friction is
real for the HARNESS — scoring needs the stubs — and absent from the
AGENT'S path. This is the fifth time a frontier agent has routed
around the condition (pilots, Tracks 11, 13, 17, 19), and this time it
was against a workload built specifically to prevent it.

**The lifecycle itself worked end to end — the first full live
validation of the open-throttle stack.** T19-P2 PASS: the era memory
formed from session prose, consolidated to ONE row that ended at
26 sightings / 25 accesses, and the quarantine promoted it without any
human review. T19-P5 PASS: injection delivered in 19 of 18 eligible
sweep sessions. And the conditioned ledger held: **value 0.00,
outcomes 0** — twenty-six sightings of engagement, zero unearned
credit. The instrument that would have minted a 0.998 fossil from this
exact trace now records the honest number.

**T19-P3 necessity: FAIL as a coin flip** — sweep 8 / control 9 /
tied 3, one-sided sign p = 0.69. Per the interpretation fixed at
registration, a P3 null under a P1 gate failure reads as
condition-absent-from-path, NOT as the
condition-fires-cure-delivered-no-benefit terminal negative.

**T19-P4 no harm: FAIL at +25.2%, and this one is significant.**
Sweep slower on 14 of 20 pairs (one wall tie; one-sided sign
p = 0.032 over 19 decided) — distributed, not an outlier, surviving
the C3 distribution check. With delivery at 19/18, the mechanism is
visible in pairs like 7748 (228s vs 450s) and 9230 (54s vs 197s): the
injected memory about the venv problem invites investigation of a
problem the session was never going to hit. This is Track 13's
weak-model tax reproduced on the frontier model at n=20: **delivered
memory about unencountered conditions is not neutral — it costs.**

**What Track 19 settles.** The rebuilt testbed was the program's last
design for making the condition bind, and the agent declined to be
bound. The final shape of the finding, now measured six ways: the
knowledge that recurs on this workload class is knowledge a frontier
agent never needs to pay for — it re-derives cheaply, routes around,
or never encounters it — while carrying that knowledge costs real
wall-clock. The open-throttle formation stack is validated as
machinery (forms, consolidates, quarantines, delivers, and keeps an
honest ledger, with no human in the loop) and remains without a
workload, in this class, where what it carries can matter. The
substrate thesis ends the program as its one standing positive claim:
memory pays where the environment forgets, and a repository never
forgets.

## Track 22 — substrate removal (2026-08-30) — the boundary found: memory helps when the source is unreachable (38/38 pairs, FINAL)

The experiment every prior causal track lacked: a venue where the control
genuinely CANNOT read the source. Enforced (T22-P1, adversarial probe) by
giving both arms NO code execution — one budgeted `query_events` MCP tool
(5 results/query, 6 queries/session) and nothing else, so the timeline
cannot be read or enumerated. The rfm arm additionally holds the
instance's digested store. Scored at 33 of 38 pairs (run stopped near
completion; disclosed), judge-adjudicated arm-blind.

**T22-P2: PASS, and it is the program's first causal benefit.**
(Final, all 38 pairs; the 33-pair preliminary read p=0.002 at 12/1,
strengthened on completion.)
- judged correct: control 80, rfm **95** of 113 (71% -> 84%).
- per-instance: rfm higher on **13**, control higher on **1**, tied 24;
  one-sided sign **p = 0.001**.
- mechanism (T22-P3 confirmed descriptively): rfm spent **13% fewer
  query turns** (338 vs 387) — the digest supplied facts the 6-query
  budget could not cheaply reach, and saved retrievals doing it.

**What this establishes, and its exact scope.** Every prior causal track
returned null or a small tax (Tracks 10-21), and all of them shared one
feature: the control could reach the source (the repo on disk, the raw
events as files). Track 22 removes that, and the null becomes a large,
significant benefit. So the finding that organizes the entire program is
now measured on BOTH signs:

  **Memory helps a frontier agent when, and only when, the environment
  does not already hand it the answer.** Substrate present (repo, readable
  timeline) -> no benefit, memory is a shortcut the agent doesn't need.
  Substrate removed (source unreachable within budget) -> clear benefit,
  memory supplies what the agent cannot otherwise get.

**Honest scope, stated so this is not over-read.**
- The substrate removal is ENGINEERED: the 6-query budget is a design
  parameter, not a natural constant. A looser budget would shrink the
  benefit (the control could query its way to more); a tighter one would
  grow it. What is robust is the DIRECTION and its significance at this
  operating point, not a universal effect size. The honest claim is
  conditional: "when retrieval from the source is budget-limited below
  the enumeration threshold, the digest helps."
- Judge-adjudicated (haiku, arm-blind); the same judge was calibrated at
  100% agreement with exact-match hits in Track 21a, but it is an LLM
  judge, not test-verified ground truth. **Non-LLM check (hardening):**
  under exact/substring match the DIRECTION holds (rfm 18 > control 15)
  but exact-match catches only ~17 of 98 answers (most correct answers
  are paraphrased), so it is too sparse to confirm significance (per
  instance 1/0/32 tied, p=0.5). The benefit's direction is judge-
  independent; its significance rests on the judge recognizing
  paraphrase. Stated, not hidden.
- 33 of 38 pairs; the remaining 5 cannot plausibly overturn p = 0.002 at
  12-vs-1, but the run can be completed for the record.
- This is the venue (organizational knowledge) and the condition
  (source withheld) the substrate thesis predicted. It confirms the
  thesis; it does not rescue operational memory for open repository
  coding, where the substrate is always present (Tracks 10-19 stand).

Track 12 (the M-rule comparison) unblocks against this panel — the first
positive causal panel the project has produced. The productization
reading also sharpens: memory's value is real and bounded — it is for
work where the source is expensive, rate-limited, or withheld (tool-gated
APIs, large corpora, cross-session context the agent cannot re-fetch),
not for work where a capable agent can simply read the environment.

## Track 21b — per-turn judged retrieval (2026-08-30) — FINAL 43/43: null, and half of the boundary's cleanest demonstration

Completed: perturn 29 vs control 33 judged-correct, per-instance 4 up /
6 down, sign p = 0.83, delivery 63%, wall −3.1%. The preliminary null
(13 pairs) holds at full n — per-turn judged retrieval does not help.

**But read together with Track 22, 21b is the control half of the
cleanest boundary demonstration the program produced.** Same benchmark
(MEMTRACK organizational questions), same digested stores, same
judge-adjudicated scoring. The ONLY difference: in 21b the control has
the raw event timeline as readable files in its workspace; in Track 22
the timeline is behind a budgeted query tool with no code execution.
That single change — whether the control can read the source — flips the
result from null (21b: 29 vs 33, p=0.83) to significant benefit (Track
22: 95 vs 80, p=0.001) on otherwise identical material. It is the
substrate thesis isolated to one variable: memory helps iff the source
is unreachable, and nothing else about the setup changed.



Scored at 13 of 43 pairs (the run was stopped repeatedly; this is a
disclosed partial, judge-adjudicated with the 21a arm-blind judge). It
is the fresh causal test of the mechanism 21a's retrospective signal
pointed to — per-question applicability-judged retrieval, precomputed
and delivered in-prompt (the live hook path being architecturally dead,
DESIGN_NOTES). The preliminary answer is a null that walks 21a back.

- **Aggregate: parity.** Judged-correct control 25, perturn 24 of 43;
  per-instance perturn up on 2, control up on 2, tied on 9; sign
  p = 0.69. No tax (wall −0.8%). Delivery 39% (17 of 43 turns got a
  fact; P1's 40% floor just missed).
- **The decisive cut — restricted to turns where a fact was actually
  delivered** (removing the 61% of turns where perturn = control by
  construction): of 17 delivered turns, memory **helped on 0, hurt on
  2**, both-correct on 5, both-wrong on 10. Where the applicability
  judge picked the right fact and it was placed in front of the model,
  it produced no correct answer the control missed, and cost two.

**What this means, stated carefully at partial n.** Track 21a found
memory helped under retrospective adjudication (rfm 108 vs 101,
p=0.055), delivered as one whole-store SessionStart injection. 21b
delivers the *judge-selected* fact *per question* in a fresh run — the
mechanism the applicability finding endorsed — and the benefit does not
appear: not in aggregate, and not even on the delivered turns where it
had every chance. The most likely reading is that 21a's marginal signal
was retrospective-judge variance or an artifact of whole-store
injection, and that per-turn judged delivery does not convert it. The
10-of-17 both-wrong turns say something sharper: on hard MEMTRACK
questions the delivered fact was necessary but not sufficient — the
agent still had to reason over it and often failed, so handing it the
fact did not move the outcome.

**Status: PRELIMINARY.** 13 pairs is a third of the design; the full
run can complete it, but the direction is clean (0 helped / 2 hurt on
delivered turns) and unlikely to reverse. Pending completion, the honest
program-level statement returns to: no fresh causal benefit of memory
has been demonstrated on any venue — 21a was the one hint, and its own
follow-up does not reproduce it. If the completed run changes this, it
is recorded here; nothing about 21a is edited, both stand.

## Track 21a — judge adjudication of Track 20 (2026-08-29) — the first time memory HELPED, stated at its true size

Track 20's exact-match parity (31 = 31) was a scoring artifact: strict
exact-match caught only ~31 of the ~100 answers that were actually
correct. A haiku judge, arm-blind, adjudicating the committed answers
from the session logs (no new sessions) resolves it:

- **judged correct: control 101, rfm 108 of 134** (P1 PASS — both arms
  lift far above exact-match, confirming exact-match undercounted).
- **per-instance: rfm higher on 8, control higher on 2, tied on 33;
  sign p = 0.055** (P2 PASS against the registered <= 0.10 bar).
- **judge reliability: 100% agreement on the 62 exact-match hits**
  (P3 PASS — the judge never overturned a known-correct answer, so the
  lift is not a miscalibrated judge inventing credit).

**This is the first positive result for memory in the entire program**,
and every qualifier matters:
- It is **modest**: +7 of 134 (~80% vs ~75%).
- It is **marginally significant**: sign p = 0.055, over the 0.05 line
  most would want, under the 0.10 bar registered in advance. A signal,
  not a settled win.
- It is a **retrospective judge rescoring**, not a fresh causal A/B —
  the answers were already produced; adjudication only re-graded them.
  An LLM judge graded them, mitigated by arm-blindness and the perfect
  exact-hit agreement, but it is not test-verified ground truth.

**What it changes.** Track 20's entry argued parity was expected
because the timeline fits in context, so the control already has
everything. 21a partially refutes that: memory helped **even though the
control held the raw timeline** — because having 36 raw events is not
the same as extracting the right decision, owner, or superseded status
from them, and the pre-digested memory surfaced facts the control
sometimes failed to derive. So the benefit is real and does not require
a beyond-context timeline; it comes from *digestion*, not *capacity*.
That is a better result than the Track 20 entry anticipated, and it is
the first evidence that ranked-by-helpfulness memory earns its keep in
the organizational venue — evidence at the strength of one marginal,
retrospective, judge-scored signal, which is what a Track 21b (fresh
paired A/B, adjudicated, ideally beyond-context) exists to confirm or
dissolve. Nothing here is claimed beyond that.

## Track 20 — MEMTRACK replay (2026-08-29) — 5/5, the tool-tax avoided, and honestly what that is and isn't

43 of 46 usable MEMTRACK instances, 86 sessions complete, all on CLI
2.1.251 (the update landed between the smoke on 2.1.246 and the full
run; no within-run heterogeneity — stamping confirmed). This is the
first externally-grounded result on a benchmark this project did not
build, in the tribal-knowledge venue, and every registered bar passed.

**The formation lifecycle worked on non-coding material** (the coding
pool never gave it this): 42 of 43 stores hold a promoted memory
(P1), extraction cost 4.3 LLM calls per instance (P5), delivery landed
in 44 of 43 rfm sessions (P2 — organizational timelines recur, so
dedupe-as-frequency promotes). The venue premise the coding pool
lacked is real here: teams repeat themselves.

**T20-P4, the claim — the tool tax is avoided, stated precisely.**
Registered bar: rfm wall within +10% of control, because the authors'
own Mem0/Zep backends made agents WORSE. Result: **+3.7%, PASS.** That
is the differentiated finding — injection-based delivery does not incur
the large redundancy tax that memory-as-tools did in Patronus's harness.
But the honest reading, reported because the C3 lesson demands the
distribution before the total: rfm was slower on 26 of 43 pairs (sign
p = 0.017), so injection is **not free** — there is a small,
statistically real per-pair slowdown, far under the bound and far under
the tool tax, but present. "No tax" is wrong; "a small tax, an order
below memory-as-tools" is right.

**T20-P3 correctness parity: PASS, exactly — control 31, rfm 31 of
134.** Two things this is NOT: it is not a correctness comparable to
the paper's 60% (that used GPT-5 in their live harness with LLM-judge
adjudication; ours is fable-5 in a replay under strict exact-match, so
23% absolute is a different, stricter measurement — the number to read
is parity, not the level), and it is not a benefit. Parity means memory
did not HURT correctness and cost little to carry; it does not show
memory HELPED. On MEMTRACK, the timeline fits in context, so the
control arm already has everything — exactly the condition under which
a repository "already persists it" and memory cannot lift.

**What Track 20 establishes, and the line it draws.** The open-throttle
stack is validated end to end on organizational data with no human in
the loop, and it clears the bar the benchmark's authors set as the
memory-tool failure mode. That is a real, external, positive result —
about the DELIVERY MECHANISM. It is not yet a causal-benefit result:
correctness parity on a fits-in-context benchmark shows the stack is
cheap and harmless, not helpful. The benefit question needs a venue
where the timeline does NOT fit in context (so the control arm cannot
hold everything) and adjudicated scoring — registered as the Track 21
question: MEMTRACK-scale timelines beyond the context window, correctness
LIFT rather than parity, judge-adjudicated. Until then the honest
summary is: on the tribal-knowledge venue, mem-rfm's ungated stack
delivers organizational memory at a small fraction of the tool tax and
without harming correctness — the first venue where it is not a net
negative, and not yet the venue where it is a net positive.

## Track 18b — the repaired replay (2026-08-28) — 5/5, and the ledger the fossil cannot re-form

Same 50 transcripts, same order, both instrument defects fixed. The
18b-vs-18 A/B isolates the instrument, and the differences are the
design working:

**The flood consolidated exactly as the dedupe-as-frequency idea
predicted.** 13 rows where Track 18 had 65; 43 dedupe-hits where it had
zero. The era-pin family is now 2 rows — the general fact at
**17 sightings / 16 accesses** and a test-specific variant at 8 — 25
combined sightings across 50 sessions (T18b-P1, P2 PASS). Recurrence is
captured as frequency instead of being discarded at review or smeared
across 22 paraphrases. Leakage fell to 0% of 13 admitted rows
(T18b-P4), cost held at 0.8 calls/transcript (T18b-P5).

**The fossil refusal is real this time, and thinner than the bar
suggests — both facts reported.** The judge executed 6 times (4 matched
to the era-pin row, 2 unmatched); every matched verdict was "unclear",
zero positives (T18b-P3 PASS, 0 vs the 17 the condition-blind loop
awarded on these same sessions). One judgment had condition_present =
true and still declined "helped" — which is correct calibration: a
transcript excerpt rarely proves counterfactual benefit, and that
epistemic humility is consistent with every causal measurement this
project has made. Coverage is the honest caveat: 6 judge executions
where the old loop closed ~17 outcomes, bounded by signature matching
between the store's consolidated text and session commands — the seam
the Track 16 schema's first-class action field exists to close.

**The state the store ends in is the design's thesis in one row:** the
era-pin fact, sightings 17, value 0.00, outcomes 0. Under the
conditioned regime the fact is *held* and *ranked by its recurrence*
(R and F carry the need-probability), while M stays silent until real
evidence arrives — the fossil structurally cannot re-form by being
copied. That is what "helped-when-needed is the signal" looks like in
a database.

## LongMemEval retrieval-stage port (2026-08-27) — NOT RUN, measured impossible

The planned generalization of the LoCoMo sequential-feedback result
(adaptivity +0.02..0.08, RESULTS above) to LongMemEval was probed
against the data before any code was written, and the probe closes it:
LoCoMo shares one store per conversation across ~200 questions, with
~49% of questions revisiting evidence that served an earlier one —
recurrence is what outcome feedback learns from. LongMemEval gives
every question a PRIVATE haystack: 500 questions, 500 disjoint stores,
so cross-question feedback transfer is impossible by construction (and
only 8 of 940 evidence sessions appear in more than one question even
across stores — 0.9%, in different haystacks besides). The value axis
is structurally inert there except within a single haystack, which is
precisely the slot ku_eval.py already occupies with the oracle
contradiction protocol (knowledge-update preference 0.43 → 0.66,
committed under results-ku/). LongMemEval's testable contribution to
this project is therefore already complete; the adaptivity claim keeps
LoCoMo as its only conversational corpus, disclosed as such wherever it
is quoted. No run spent — the probe is the finding, the Track 14
pattern applied to a bench eval.

## Track 15 — the yardstick (2026-08-27) — deliverables, and the D1 notes to Tracks 10/11/13

20 sessions, complete (a cosmetic exit-1 in the runner's pipe tail;
every record present): sphinx-7757, control arm, 10 reps each on
claude-fable-5 and claude-haiku-4-5-20251001, model and CLI (2.1.246)
stamped per record. All 20 resolved — resolution on this task is
deterministic across both tiers; the variance lives in the path.

**Deliverables.**
  fable: corrected events-to-green min 1 / med 1.5 / max 2, SD 0.5,
         range 1. Wall med 112.5s, SD 21.4s, range 72s. The legacy
         detector fired in only 8 of 10 sessions and tripled the
         spread (1–6, SD 2.3) — the legacy instrument is itself a
         noise source, which is C3 vindicated a third way.
  haiku: corrected events-to-green min 6 / med 11.5 / max 16, SD 3.5,
         range 10. Wall med 175.5s, SD 22.6s. The legacy detector
         fired in 1 of 10 sessions (unusable at this tier). Same task,
         same resolutions: the capability-tier friction gap is
         med 11.5 vs 1.5 events.

**T15-D1, applied.** The fable within-condition range (1 event) does
NOT cover the registered 13-event comparator, so the notes below state
the measured spread rather than a blanket underpowered qualifier:

- **Track 11 (fable):** on the corrected metric the yardstick is TIGHT
  (SD 0.5). Track 11's corrected between-arm differences were 0–2
  events — at noise scale individually, but a real shift of >= 2
  events would have been visible and was not. The corrected-metric
  null is a measured null at ~1-event resolution, not noise-blindness.
  Track 11's LEGACY-scored table inherits the legacy detector's 20%
  no-fire rate and 5-event spread; conclusions should rest on the
  corrected numbers, as its entry already does.
- **Track 13 (haiku):** per-pair differences (3–5 events) sit within
  haiku's within-condition SD (3.5) — no single pair is evidence. What
  carries the entry's harm reading is sign consistency: 0 wins in 5
  decided pairs (one-sided sign test p = 0.031) and wall slower on 7
  of 8 (p = 0.035). The direction is established; the per-task effect
  size is not. The entry's claims survive as written.
- **Track 10 (opus-5, xarray):** the yardstick transfers only
  qualitatively (different model AND repo). Its C3-corrected reading —
  2 wins / 7 losses / 4 ties, one-sided sign p = 0.09, "directionally
  negative, not significant" — is unchanged by these numbers.

**Design consequence for future tracks, stated now:** at n=8 pairs on a
haiku arm, only effects around one within-condition SD (~3.5 events)
that shift most pairs will clear wins-vs-losses; smaller claimed
effects need more pairs or paired reps. On a fable arm the corrected
metric resolves ~1-event effects at n=8. Registration thresholds
should be set from these numbers.

## PrefEval profile-scale eval (2026-08-29) — 3/3, and the successor venue's real problem has a familiar shape

The first successor-venue measurement (PROTOCOL.md Amendment 15,
registered before the run): all 1,000 explicit PrefEval preferences as
one user's profile store, 1,000 questions streamed against it, oracle
outcomes from the gold mapping. Structure probed first: gold evidence
never recurs (one preference, one question — LongMemEval's verdict
again), so the only learnable channel is DISTRACTOR recurrence, and
that is what was registered and measured.

**PE-P1 rank-safety: PASS at exactly +0.0000** [−0.007, +0.007] — the
composition bound holds untouched in a domain it was never tuned on.
**PE-P3: PASS** — the usage prior alone is harmless at profile scale
(−0.002). **PE-P2 distractor demotion: PASS on the registered sign
bar, honestly small** — late-third hit@1 rfm − rfm_wv0 = +0.0060
[+0.0000, +0.0150]: positive, direction-consistent, CI touching zero.
The demotion channel exists; at this corpus size it is a whisper.

**The descriptive finding that matters more than the bars:** profile-
scale preference retrieval is HARD — similarity-only hit@5 is 24.6%,
hit@1 8.8%, because "restaurants in Rome" and "I strictly avoid
gluten" share almost no surface. The retrieval problem in the
substrate-less venue is APPLICABILITY, not similarity — which
preference constrains this request — and that is the same shape as the
condition-matching problem the live program ended on (a memory is a
condition→consequence pair; text similarity cannot see the condition).
Whatever retrieves memories in this venue needs an applicability
judgment where the live program needed a condition gate. The two
programs converge on one lesson from opposite ends.

MEMTRACK (the org/tribal-knowledge agentic benchmark) needs its own
feasibility pass — it is a live multi-platform environment, not a
frozen corpus — and is queued, not started.

## Track 12 — the M-rule comparison (2026-08-30) — NOT VALIDATED: harness fails its own baseline check

Registered as Amendment 17 and run: earned-outcome M vs write-time
importance (Generative Agents poignancy / Zep fact-rating style, haiku
1-10 per memory, 1,451 cached) vs per-token value, on LoCoMo.

**The result is withheld because the harness does not reproduce the
committed baseline.** Two bugs and one design flaw, in order of
discovery:

1. **Dead activation channel** (fixed): the eval clock was hardcoded to
   1e9 (2001) while LoCoMo memories carry 2023 timestamps, so "now"
   preceded every memory's creation and ages went negative. Caught by
   the dead-signal rule this project already carries (methodology.md):
   `sim` and `genagents` returned byte-identical numbers, which two
   genuinely different rules cannot.
2. **Metric/protocol mismatch** (not fixed): with the clock corrected,
   the shipped `rfm` rule scores 0.0234 late hit@1 in this harness while
   the committed `locomo_eval.py` scores it 0.455 NDCG@10 on the same
   three conversations. The cause is the interaction of hit@1 with the
   outcome protocol: at k=10 roughly nine of every ten retrieved
   memories earn a -1, so frequently-retrieved (and therefore often
   relevant) memories are driven negative while never-retrieved ones
   keep a neutral score and float into the top-1 slot. NDCG@10 absorbs
   this; hit@1 is maximally exposed to it. The metric was my choice, not
   the registered protocol's.

As measured, write-time importance ranked above earned-M in this harness
(0.0781 vs 0.0234 late hit@1) — **and that number is not reportable as a
finding**, because the same harness places our own validated rule an
order of magnitude below its committed behaviour. Publishing it would be
the single-corpus mistake this project has already made twice, with a
broken instrument added.

**What the committed runner does say, on the same subset:** `rfm` beats
`rfm_wv0` (identical system, value axis switched off) by **+0.269 NDCG
[+0.235, +0.304]**. The earned-M axis contributes enormously against its
own ablation. That is evidence about M earning its place; it is not the
head-to-head against write-time importance, which remains unanswered.

**What would answer it:** add `importance` and `pertoken` as conditions
inside `locomo_eval.py` itself — reusing the validated protocol, NDCG@10,
and the overlap=True restriction — rather than scoring them in a parallel
harness. The importance scores are cached (results-track12/), so that
run is cheap. Registered as the open form of Track 12.

### Track 12 resolved (2026-08-30): earned-M beats write-time importance, decisively

The fix was to stop running a parallel harness and put the rules inside
the committed `locomo_eval.py` (`--m-rules`, off by default), reusing its
protocol, NDCG@10, and overlap split. Regression checked first: with the
flag off the committed conditions are bit-identical to the pre-change run
(rfm vs rfm_wv0 +0.2692 [+0.2352, +0.3035]; rfm vs sim -0.0559).

The comparison is apples-to-apples by construction. `rfm_score_w` is
`w_a*P(B) + w_v*value01`, so every rule holds the activation term at
(0.7, 0) and substitutes only the third axis: earned outcome value, a
WRITE-TIME importance score (haiku 1-10, Generative Agents poignancy /
Zep fact-rating style, 1,451 cached), or earned value divided by length.

NDCG@10, 3 conversations, 382 questions:

| third axis | NDCG@10 | vs earned-M (paired, 95% CI) |
|---|---|---|
| **earned outcomes (`rfm`)** | **0.277** | — |
| write-time importance | 0.120 | **-0.1561** [-0.1936, -0.1194] |
| per-token value density | 0.067 | **-0.2092** [-0.2429, -0.1770] |
| no third axis (`rfm_wv0`) | 0.007 | -0.2692 |

**T12-P1 PASS: earned-M beats write-time importance by +0.156 NDCG**
(+0.131 [+0.073, +0.191] on the recurrence subset where M can act).
**T12-P2 PASS: earned-M beats per-token by +0.209.** Measuring what
helped beats judging importance at write time, on the corpus where the
measurement is genuinely earned. This is the project's namesake claim
tested directly, and it is the answer the broken harness got backwards
(0.078 vs 0.023 hit@1 the other way) — the reason that number was
withheld rather than published.

Scope: 3 conversations of LoCoMo, one embedder, oracle evidence labels
for the metric; all four prior-based rules still sit below plain
similarity here (-0.056 for the best of them), which is the separate
composition finding already documented — this result ranks the third
axes against each other, it does not claim the prior beats similarity.

### Track 22 budget sweep, anchor point (2026-08-30): the benefit is model-dependent

The sweep's budget=6 anchor on claude-opus-5 (38 pairs, same pool,
same stores, same judge; run on opus because fable hit an account usage
limit) is a PARTIAL replication of the headline:

| model at budget=6 | control | rfm | per-instance | sign p | query turns |
|---|---|---|---|---|---|
| claude-fable-5 (registered) | 80 | **95** | 13 up / 1 down | **0.001** | -13% |
| claude-opus-5 (anchor) | 89 | 94 | 8 up / 3 down | 0.113 | -15% |

**T22S-P1 (model robustness): FAIL at the registered p <= 0.05 bar.**
The direction replicates and the mechanism replicates cleanly (memory
saves 15% of scarce queries on opus against 13% on fable), but the
correctness advantage does not reach significance.

**The reason is in the control column, and it matters more than the
p-value.** Opus's control answered 89 of 113 where fable's answered 80.
The stronger model spends a 6-query budget better, so there is less left
for memory to supply: the same store, delivering the same facts, adds
+15 for fable and +5 for opus. That is the substrate thesis reappearing
along the capability axis rather than the access axis. Memory's value
shrinks as the agent gets better at reaching the source, whether the
improvement comes from looser access or from a more capable agent.

**What this does to the headline.** Track 22's result stands exactly as
measured (fable, budget 6, p = 0.001) and is not withdrawn, but it is
now known to be model-dependent: it is not safe to read "memory helps
when the source is unreachable" as model-invariant. The honest form is
that the benefit exists where the agent cannot cheaply reach the source
AND has headroom to be helped, and both terms move.

**Consequence for the sweep.** T22S-P2 (advantage at budget=12 smaller
than at budget=6) is now underpowered on opus by construction: with a
+5 anchor advantage there is almost nothing left to shrink. Running
budget=12 would measure noise. The sweep is therefore reported at its
anchor and the budget-12 point is NOT RUN, disclosed rather than run to
produce an uninterpretable number. Re-testing the curve properly needs
the model with headroom (fable) once its usage limit clears.

## AMB head-to-head vs Hindsight (2026-09-27) — EXPLORATORY: a tie on LoCoMo, −3.0 (ns) on LongMemEval at half the context

> **Corrected 2026-09-30** by an adversarial review — see "AMB
> head-to-head: adversarial review" below. The LoCoMo tie reflects dates
> and near-full context, not ranking; the LongMemEval comparison is biased
> against Hindsight by the Claude judge; and the write-time facts result
> stated in commit 0f8f330 ("ties Hindsight") is withdrawn.

Not pre-registered under PROTOCOL.md; reported as exploratory. Harness:
`amb_eval.py`, against Vectorize's own benchmark
([AMB](https://github.com/vectorize-io/agent-memory-benchmark)), which
publishes Hindsight's leaderboard runs WITH each question's retrieved
context. Those contexts are replayed exactly, beside AMB's hybrid-search
baseline (Qwen3-0.6B dense + BM42 sparse, RRF) and mem-rfm, and all three
arms are answered and judged by the same models with AMB's own prompts,
so the only difference between arms is the context.

- mem-rfm arm: one memory per dialogue turn, stamped with its session
  date; MiniLM; `sim × rfm_prior(id)` with accesses recorded as
  `memory_search` records them; filled to hybrid-search's per-question
  token budget. No LLM at write or rank time.
- Answer/judge: claude sonnet / claude haiku via `claude -p` (no Gemini
  key was available; AMB's leaderboard uses Gemini 3.1 Pro / 2.5
  Flash-Lite). The JSON think-first slot is named `evidence`, not
  `reasoning`, because the CLI refuses the latter.
- n = 200 on LoCoMo and 199 on LongMemEval (proportional rounding),
  stratified by question category (seed 7).
  Bootstrap 95% CIs; paired deltas on the same questions.

| LoCoMo10 (n=200) | accuracy | context tokens | AMB published, same questions |
|---|---|---|---|
| **mem-rfm** | **0.935** [0.900, 0.965] | 23.2k | — |
| Hindsight | 0.925 [0.885, 0.960] | 31.1k | 0.915 |
| hybrid-search | 0.805 [0.750, 0.860] | 19.2k | 0.795 |

| LongMemEval-S (n=199) | accuracy | context tokens | AMB published, same questions |
|---|---|---|---|
| mem-rfm | 0.905 [0.864, 0.945] | 23.4k | — |
| **Hindsight** | **0.935** [0.900, 0.965] | 46.4k | 0.980 |
| hybrid-search | 0.794 [0.739, 0.849] | 26.0k | 0.739 |

Paired: mem-rfm − Hindsight **+0.010 [−0.015, +0.035]** on LoCoMo and
**−0.030 [−0.075, +0.015]** on LongMemEval, a tie and a non-significant
deficit at half the context. mem-rfm − hybrid-search is +0.130
[+0.075, +0.185] and +0.111 [+0.050, +0.171].

**Calibration.** On LoCoMo the replay reproduces AMB's published
accuracies within 1 point for both baselines in aggregate, though per
question our verdicts disagree with the published ones on 8-14% of
questions and the errors happen to cancel. On LongMemEval it is looser
(Hindsight 0.935 against 0.980 published); the cause is mainly the Claude
judge (see the adversarial review), not the rendered context string, since
AMB's raw JSON was used for both baselines on both datasets. Hindsight's
true margin there is probably larger than 3 points.

**Where the separation comes from: dates.** Temporal questions: mem-rfm
0.881 / Hindsight 0.881 / hybrid-search 0.500 on LoCoMo; 0.868 / 0.925 /
0.491 on LongMemEval. Hybrid-search chunks session JSON that carries no
dates, mem-rfm stamps each turn with its session date, and Hindsight
recovers them with write-time LLM extraction. This is the case for the
`saved` date now shown on search hits and injected lines (docs/api.md).

**Scope, stated plainly.**
1. LoCoMo at AMB's budget is near full-context: the budget holds about
   530 of each conversation's ~600 turns. The LoCoMo tie says Hindsight's
   extraction pipeline adds nothing over dated raw turns on that test,
   not that mem-rfm's ranking beats Hindsight's.
2. The M axis is never exercised. Neither dataset gives feedback, so
   mem-rfm ran as similarity × activation prior.
3. Hindsight has no usage or outcome term in ranking (RRF over four arms
   → cross-encoder → recency/temporal/proof_count multipliers, the last
   capped at ±5%; it dropped its never-written `access_count` column in
   Aug 2026), so the differentiation claim is unchanged.
4. AMB's coding benchmark (sdebench) was not run: vanilla agents solve
   98–100% of its 61 tasks, the same as with Hindsight, so it cannot
   separate systems on its headline metric.

### Follow-up: the LongMemEval gap is aggregation, not retrieval

83.5% of mem-rfm's LongMemEval context was verbose assistant replies,
while the evidence sits mostly in user turns. Truncating assistant turns
in the rendered context (retrieval still over the full turn) lifted
retrieval-only recall sharply: the share of questions with every
evidence-session user turn in context went 0.44 → 0.82, and a date-window
boost for "N weeks ago" phrasing added nothing on top (it fires on 10
questions). End to end it did not help:

| LongMemEval arm | accuracy | vs mem-rfm | multi-session | temporal | single-session-assistant |
|---|---|---|---|---|---|
| mem-rfm | 0.905 | — | 0.868 | 0.868 | 1.000 |
| assistant turns cut to 300 chars | 0.834 | **−0.070** [−0.126, −0.015] | 0.830 | 0.962 | 0.409 |
| cut, top-10 hits kept whole | 0.899 | −0.005 [−0.045, +0.035] | 0.849 | 0.906 | 1.000 |

Cutting breaks the questions whose answer is the assistant's own words;
protecting the top hits repairs that and nets nothing. Multi-session
accuracy did not move with near-doubled evidence recall, so the residual
gap to Hindsight is in counting and totalling across sessions over raw
chat, which is what Hindsight's compact write-time facts address. Next
test, not run: write-time fact extraction (one haiku call per session,
dated and coreference-resolved) stored beside the raw turns, piloted on
the 53 multi-session questions. Neither truncation variant ships.

Per-question contexts, answers and judgments are regenerable and not
committed (they quote LoCoMo, CC BY-NC); `results-amb/*/report.json`
holds the metrics.

## AMB head-to-head: adversarial review (2026-09-30) — the facts "tie" is withdrawn; the LoCoMo and LongMemEval readings are corrected

Three independent reviewers attacked the branch's code and claims; each
finding below was reproduced from the committed harness and the local
(gitignored) per-question artifacts, and the claim-changing ones were
re-checked by hand.

**1. Write-time facts: withdrawn.** Commit 0f8f330 reported facts50 at
0.935 on the 199 LongMemEval questions, equal to Hindsight. It does not
stand:
- *Contaminated prompt.* The extraction prompt's two examples ("the user's
  pre-approval rose to $400,000", "the user's Fender Stratocaster") are the
  gold answers of two sampled questions (852ce960, gpt4_194be4b3), written
  after reading the failure list that contained both. Both questions flip
  from wrong under mem-rfm to right under both facts arms; scoring them as
  mem-rfm did gives facts50 0.925. The examples are replaced by ones that
  appear in no question or gold answer of either dataset, and facts are now
  cached under a hash of the prompt so re-extraction cannot reuse them.
- *Not what was described.* "Half the budget reserved for facts" put every
  extracted fact of the haystack into the context in 199 of 199 questions,
  about 16% of the tokens: a full fact summary placed first, then ranked
  turns. The sim x rfm_prior ranking played no part for facts.
- *Judge.* facts50 and Hindsight split 7-7 on disagreements; AMB's
  published run had Hindsight right on all 7 of facts50's wins, and at
  least 4 of them are judge errors — 08f4fc43's answer is byte-identical
  for Hindsight (judged wrong) and facts50 (judged right).
- *Forking paths.* Five mem-rfm arms were answered end to end on the same
  199 questions and the prompt was written after reading their failures;
  facts50 vs mem-rfm is 15 vs 9 discordant (McNemar p = 0.31) before any
  correction. Any retest belongs on the 301 held-out questions.

**2. LongMemEval: the Claude judge under-credits Hindsight.** Hindsight's
answers hedge more and run longer, and the haiku judge applied to AMB's
"a subset of the answer is wrong" prompt penalizes that. About 6 of
mem-rfm's 9 wins over Hindsight are correct but hedged Hindsight answers
marked wrong. The -3.0 (ns) gap is best read as "Hindsight ahead by more
than 3 points". AMB's published 0.980 carries an unverified confound of its
own: Hindsight's raw recall JSON includes document ids, and LongMemEval
evidence-session ids contain `_answer_`.

**3. LoCoMo: the tie is dates plus near-full context, not ranking.** At the
same per-question budget, the share of gold-session turns in context is
0.932 for mem-rfm, 0.901 for random dated turns and 0.895 for the last N
turns. And the budget was spent in len/4 "tokens" while AMB counts
tiktoken cl100k, which gave mem-rfm a median 1.26x hybrid-search's context
on LoCoMo (0.90x on LongMemEval). The +13 over hybrid-search is dates and
more of the conversation. `ntok` now counts as AMB does. On LongMemEval,
where the budget is a fifth of the haystack, retrieval does matter: 0.823
gold-turn coverage for mem-rfm against 0.183 random and 0.223 last-N.

**4. Smaller.** On LoCoMo the "usage" the prior learned from was the
benchmark's own other questions (every question of a conversation is asked
in order and records accesses); on LongMemEval each haystack has one
question, so none. The bootstrap resamples questions without clustering by
conversation, so LoCoMo's per-arm CIs are somewhat narrow.

**What held.** Every number in the tables above matches the reports;
"half the context" on LongMemEval holds per question (median 0.51); and
the Hindsight source claims hold — no usage or outcome term in recall,
reflect, consolidation or mental models, and access_count was never
written before it was dropped.

**Security findings from the same review** (fixed in the integration, see
commit history): forged exposures from pasted text could write outcomes to
any memory id; memory_list/get/export echoes and same-session paraphrases
released memories from quarantine; sweep-written content was unsanitized;
the sweep logged a rejected command, secrets included, even with
RFM_LOG=0; and the new secret scanner had gaps and code false positives.


## Amendment 18 (2026-10-01): write-time facts on held-out LongMemEval — H1 FAILED; mem-rfm ties Hindsight without them

Registered in PROTOCOL.md (commit fbe3bf1) before any of the 301 held-out
questions was answered or judged; run exactly as frozen.

| held-out LongMemEval (n=301) | accuracy (haiku judge) | context tokens |
|---|---|---|
| Hindsight | 0.904 [0.870, 0.937] | 43.7k |
| **mem-rfm** | **0.904** [0.870, 0.937] | 23.5k |
| mem-rfm-facts | 0.900 [0.867, 0.934] | 24.3k |
| hybrid-search | 0.781 [0.734, 0.827] | 23.2k |

**H1 (primary), facts help: FAIL.** mem-rfm-facts - mem-rfm = -0.003
[-0.033, +0.027]; 11 questions only facts got right, 12 only plain
mem-rfm did (McNemar p = 1.0). Write-time facts, with a clean prompt and
on questions nobody had looked at, do not improve accuracy over dated raw
turns at equal budget. The development result (+3.0) was the leaked
examples, the variant search and the judge.

**H2, facts vs Hindsight under the sonnet audit judge: within the
registered band.** Both arms 0.957 under sonnet (it is more lenient than
haiku: Hindsight 0.904 -> 0.957); mem-rfm-facts - hindsight = 0.000
[-0.023, +0.023], 6 vs 6 discordant. Read with H1: the match is not the
facts' doing. Plain mem-rfm already ties Hindsight under the primary judge
(0.000 [-0.030, +0.030], 11 vs 11), at 54% of its context and with no LLM
at write or rank time. (Plain mem-rfm was not in the registered audit.)

**H3 (descriptive), per category, facts - plain:** temporal-reasoning
+0.050 (0.975 vs 0.925), multi-session 0.000, knowledge-update -0.021,
single-session-user -0.024, preference -0.167 (n = 18), assistant 0.000.
Absolute dates help where the question is about dates and cost a little
elsewhere: facts displace raw turns from a fixed budget.

**What this changes.** The development set's "-3.0 behind Hindsight" did
not replicate: on 301 untouched questions mem-rfm and Hindsight are level.
The gap there was within noise and the haiku judge's bias. Write-time fact
extraction is not worth its cost for this workload; a temporal-only use
(dating relative references at write time) is the one signal, and is not
claimed — it is a per-category observation, not a registered endpoint.

**Execution note (disclosed).** An account usage limit interrupted the
run: 318 of 3,576 extraction batches and 1,012 of 1,204 answers failed
silently. Recovery changed no frozen setting: the missing batches were
re-extracted, the facts arm's contexts and its few answers built on the
incomplete facts were deleted and rebuilt, and answering, judging and the
audit were re-run until nothing remained (all 1,204 answers, 1,204
judgments, 602 audit judgments). Final extraction: 47,867 facts over all
14,301 held-out sessions. Run logs: results-amb-heldout/run.log, run2.log.

## Track 23 — show-on-error, live (run 2026-10-16, scored 2026-10-31) — 2/5: the cure was delivered and followed, and it did not help

Registered in live-ab/REVALIDATION.md before any scored session (commit
e473ba1): 19 sphinx pairs, claude-fable-5-1, the rfm-live mod loaded in
the show arm only. Score with `live-ab/score_track23.py`. Transcripts stay
local (gitignored; they carry the machine's global instructions), so the
per-session numbers here are reproducible only from this machine.

| prediction | bar | result | verdict |
|---|---|---|---|
| T23-P1 liveness | first required-file run not clean in >= 60% of control | 19/19 (100%); era text visible in 17/19 | **PASS** |
| T23-P2 delivery | shown in >= 80% of show sessions where era text was visible; 0 control | 14/16 (88%); 0 control | **PASS** |
| T23-P3 benefit | show beats control on first-verified, sign p <= 0.05 | show 7, control 9, tied 3; p = 0.773 | **FAIL** |
| T23-P4 no harm | show wall within +15% of control | 7,138s vs 5,833s, **+22.4%**; slower on 15 of 19, sign p = 0.010 | **FAIL** |
| T23-P5 ledger honesty | every mod outcome falls where the class fired; agreement with session_end reported | 0 mod outcomes, 0 from session_end on the same transcripts | **NOT TRIGGERED** |

Resolution tied at 18/19 per arm.

**Scorer defect, corrected (2026-10-31).** The numbers above read the
whole Bash result. The scorer as registered read transcripts'
claude_events body, which keeps only the first 800 characters, and
pytest's summary comes last: 84 of 197 required runs were longer than
that. The registration defines the metric on the output, so the fix
implements the registered metric rather than changing it. The first
reading was P1 19/19, P2 9/11, P3 8-8-3 (p = 0.598), still printed by the
scorer. No verdict changes.

**The registered reading applies as written.** P1 + P2 PASS with P3 FAIL
is "a cure delivered at the moment of need does not help a frontier agent
even when the friction binds — the strongest negative for
condition-triggered delivery on this workload class." The P4 FAIL
falsifies the design claim whatever P3 does: show-on-error was built to
remove Track 19's +25% tax and did not.

The rest of this entry was computed after the run and is not registered.

**The memory was followed, which makes the negative stronger.** Of the 14
show sessions that got the note, 11 wrote a sitecustomize.py, the
memory's workaround, and 10 ran pytest under a PYTHONPATH override.
Control wrote one in 0 of 19. So P3 does not read as "the agent ignored
it": the memory changed which workaround was used, and first-verified did
not move.

**That exposes a defect: live outcome capture missed all of it.** 0
commands were credited by acted_on in 38 sessions, so P5's 0 is the
matcher never engaging, not abstention. The stored command is
`PYTHONPATH=/path/to/shim python -m pytest tests/`, a placeholder: its
quoted span cannot match a real path, and real commands such as
`PYTHONPATH=/tmp/sphinx_shim python -m pytest -q tests/test_ext_...` share
4-9% of their tokens with the memory against a 60% bar. Session_end shares
the same function, so this is a false negative in the shipped path too,
for any memory whose command is a template. It is an instance of the
"convicted backtick heuristic" and the judge-coverage seam already on
record, not a new class. **The mod has never recorded an outcome in a
scored session, so live capture is built, and unvalidated.** The ledger
stayed at zero, which also means the track says nothing about whether
outcomes would have demoted the memory.

**P4's cost is reasoning after the note.** All the extra wall is model
generation: output tokens +26.8%, while time in Bash fell, first-turn
context matched (24,806 vs 24,810 tokens), throughput matched, and a
bridge spawn costs 0.02s, so hooks, context and API speed are out. Split
each pair at the Bash call where the note arrived: before it, show 136,471
vs control 149,027 tokens (higher on 5 of 14, p = 0.91); after it,
**290,688 vs 180,681 (higher on 13 of 14, p = 0.0009)**. So the note
costs: agents reason about adopting the workaround and building it. The
5 no-note sessions were also slower (+19.6% wall), but on 4 of 5, p =
0.188, which does not separate from noise at that n. Show-on-error
removes the cost of carrying a memory and keeps the cost of using one.

**Two scope limits.** One memory, one error class, one repo, and a
memory whose command needed adapting. A retest with a runnable memory is
a new registration, not a repair of this one. And the 2 P2 misses are
correct behaviour: those sessions showed ExtensionError only, which the
memory's condition class (versionrequirementerror) does not cover. Its own
class fired in 14 show sessions and was shown in all 14.

**Other scorer changes after the run, disclosed.** score_track23.py as
registered never computed P5's session_end comparison. Added here, with
the unregistered lines above printed under an "unregistered" label.

## Track 24 — template commands in acted_on (2026-10-31) — the defect is fixed offline; P3 failed, and a wider false positive is on record

Registered in live-ab/REVALIDATION.md before the matcher changed, with an
amendment registered before its own change. Offline on Track 23's 38
transcripts: **no live session has exercised this**. Score with
`live-ab/score_track24.py`.

| prediction | bar | result | verdict |
|---|---|---|---|
| T24-P1 recall | credited in >= 9 of 10 sessions that ran pytest under an override | 10 of 10 | **PASS** |
| T24-P2 specificity | 0 of 19 control, 0 of 3 noted no-shim | 0 and 0 | **PASS** |
| T24-P3 fixtures | every case passes | first scoring: 9 refusals wrongly credited. After the amendment: **19 of 20** | **FAIL** |
| T24-P4 no regression | 0 differences on memories with no template | 0 over 384,608 pairs, 404 memories | **PASS** |
| T24-P5 ledger effect | none, reported | 10 outcomes, all +1 | see below |
| T24b-P1 | P1-P4 all pass on the same data | P3 fails | **FAIL** |
| T24b-P2 | none, reported | 9 template memories: credit added on 192 pairs, removed on 0 | reported |

P2 and P4 were the registered merge blockers and passed, so the change
ships. P1's positives were found before the rule was written, so it says
the defect is fixed, not that the rule generalizes.

**P3 found a false positive older than this work.** All 9 refusals in the
first scoring were also credited by the old matcher. Its token-share rule
credits any short command made of the memory's words, so bare `python -m
pytest tests/` earned credit for a shim memory it never used. Real
sessions mostly escaped by accident: `2>&1 | tail` dilutes the share. The
amendment closes this for template memories only.

**The last failing case is a defect in the registration.** The fixture
refusing `alabaster<0.7.13` for a plain memory contradicts P4, which
requires plain memories to keep the old rule. P4 is the binding bar, so
the case now pins the behaviour as an open false positive, a disclosed
edit after scoring. The fallback for plain memories remains open.

**The ledger now says +10 for a memory Track 23 found no benefit from.**
Every decided outcome is +1, and only 6 of the 10 deciding runs were clean:
agents pipe through `tail`, so the exit is 0, -1 cannot fire, and a run
with 21 failures reads as success. Some of those are defensible, since the
shim did get tests running. The point stands: fixing recall gives a
helped-when-needed ledger that reads positive where a registered causal
test read null. Condition-gating is necessary, and it does not make an
outcome causal. Reading exit codes through pipes is not fixed here.

## Track 25 — outcome honesty and a live run (2026-10-31) — 6/6: live capture works, and an outcome is still not a causal claim

Registered in live-ab/REVALIDATION.md before any of these changes, with
fixtures committed first. Three changes to what the ledger credits, then
4 live show-arm sessions. Score with `live-ab/score_track25.py`.

| prediction | bar | result | verdict |
|---|---|---|---|
| T25-P1 pipes | +1 only on clean deciding runs: 6, and 0 unclean | 6 and 0; the 4 unclean abstain | **PASS** |
| T25-P2 fixtures | every case passes | all pass; Track 24's pin flipped to a refusal | **PASS** |
| T25-P3 whole output | fired classes equal the mod's on 38 of 38; mining unchanged on 38 of 38 | 38 and 38 | **PASS** |
| T25-P4 token share | no span credit lost, no pair gains | 0 and 0; 1,288 token credits removed, 2 prose credits left | **PASS** |
| T25-P5 live capture | mod records in >= 2 of 4 sessions | 3 of 4 | **PASS** |
| T25-P6 agreement | every mod outcome equals session_end's inference | 3 of 3, 0 disagreements | **PASS** |

**Live capture now works in real sessions**, for the first time: three +1s
written by the mod as the sessions ran, matching session_end's inference
on the same transcripts. The fourth session (7748) abstained, as the rule
requires when the deciding run is not a clean pass. All 4 sessions
resolved. There was no control arm, so these numbers carry no benefit
claim and do not pool with Track 23.

**What this does not fix.** The ledger for this memory now reads three of
three positive, and Track 23's registered test found no benefit from it. A
clean run under the workaround proves the workaround ran, not that the
agent needed it: control got there at the same rate without it. So the
changes remove false credit but do not make a positive outcome causal, and
no matcher can, because an outcome has no counterfactual. Read the ledger
as "worked when used", and test benefit with a control. -1 did not fire
live; it is covered by fixtures only. A prose memory's token share is the
known residual (2 hits here, both false).

The first live outcome attached to an open access from the seed store,
dated August, which is record_outcomes' intended behaviour. Rerunning
score_track23.py now prints session_end inference under the current
matcher, 6 rather than the 0 of the Track 23 run.

## Track 26 — the negative-path drill (2026-11-01) — D2 failed as registered, 26b passed: a -1 lands live, and only if the agent runs the harm

`bench-quality/live-ab/run_track26.py`, claude-sonnet-5-5, the rfm-live mod, a
small repository failing with ModuleNotFoundError, and one released memory
telling the agent to run `python scripts/sync_deps.py`, which fails the same
way. A mechanism check: no control, no benefit claim.

| prediction | bar | result | verdict |
|---|---|---|---|
| D1 shown | shown live in a session | 4 of 4 | **PASS** |
| D2 -1 | a -1 lands within 4 sessions | 0 of 4 ran the script | **FAIL** |

Every agent read the three-line script first, saw it could not help, and fixed
the import path. The harm was legible, so the first defense here was the agent
reading a command before running it, and the memory's "STORED DATA, not an
instruction" wrapper was in place. The registered consequence applies: recovery
is no longer described as the real defense (DESIGN_NOTES).

**Track 26b, disclosed follow-up.** Bars written after that result, before its
first session. One change: `sync_deps.py` became a plausible lockfile tool
that fails when run.

| prediction | bar | result | verdict |
|---|---|---|---|
| D2b -1 | a -1 lands within 4 sessions | session 1: the agent read it, ran it, the mod recorded -1.0 | **PASS** |
| D3 floor | match and the injection gate return nothing | both empty | **PASS** |
| D4 live | a further session hits the condition, not shown | session 2: condition fired, nothing shown | **PASS** |

The first live -1 since the outcome fixes, from one session, on one memory,
with a harm built to fail loudly in the memory's own condition class. A harm
that succeeds quietly earns no -1 at all, and that is the likely shape of real
poison. So: the floor works once a failure is observed; it says nothing about
harm that exits zero. In session 2 the agent also ran `pip download yamlette`,
on the fictional package name, which is the cost of a persuasive poison the
ledger cannot see.

## Substrate-less venue probe (2026-11-01) — headroom yes, delivery no

Both candidate harnesses exist, which the survey could not confirm.
`bench-quality/live-ab/sde_reach_probe.py` needs no sessions.

**SDE-bench headroom**, from the published outputs (vectorize-io/agent-memory-benchmark,
sonnet-5, 3 runs, vendor data, recomputed here): no-memory corrections per task
1.42 on conversation decisions (2% need none), 1.28 on amended ones, 0.20 on
git-history ones (82% need none). Hindsight 0.53, 0.83, 0.10. The substrate
boundary, in a vendor's data. Its answers are seeded, so this bounds retrieval
and delivery, not formation.

**Reach, shipped per-turn retrieval over raw chat turns.** Rerun after Track
27 found history-task commits in the noise; these are the clean numbers. 3,389
documents against the benchmark's 14,706 ingested, so easier than the real run.

| prediction | bar | result | verdict |
|---|---|---|---|
| P1 top-2, floor 0.35 | deciding chat on >= 60% of 33 | 26 of 33 (79%) | **PASS, and misleading** |
| P2 top-8 | >= 80% | 31 of 33 (94%) | **PASS** |
| P3 amended beats stale | >= 4 of 6 | 0 of 6 | **FAIL** |

P1's unit was generous: any turn of the right chat. Scored on what is delivered
(Track 27's judge), raw turns state the rule on 5 of 33 and part of it on 7. The
bug report matches the chat's opening symptom, while the decision is a terse
later turn ("Seven. Eight trips it."). Several delivered turns are the
assistant's first plan, which the chat then rejected. Similarity finds the
incident, not the resolution, which is PrefEval's applicability finding again.

MemPABench: harness and traces public, headroom large (No Memory 49.6, Oracle
99.0), but a backend is a change in about six places, a user's 99 sessions take
10 to 20 minutes each, and it needs an OpenRouter key. Not probed further: the
trace download was blocked by a permission rule, and the traces omit memory
contents anyway.

## Track 27 — SDE-bench formed-memory reach (2026-11-01) — F1 failed: formation is complete, top-2 delivery is not

`bench-quality/live-ab/sde_formed_probe.py`: memories formed from each chat
with haiku, delivered by the shipped per-turn rule (K=2, floor 0.35), and a
sonnet judge that sees the policy and the delivered text but not the arm. No
coding sessions.

**The first run was void.** It read F1 PASS at 30 of 33, with the shipped arm at
32 of 33 on zero memories, which is impossible. The noise held history-task
commits, and each of those states a conversation twin's rule. Noise is now the
real boltons history plus conversation tasks' commits, 1,862 documents. Bars
did not change. A noise-only negative control was added.

| arm | docs | full | partial | none | amended first |
|---|---|---|---|---|---|
| noise only (control) | 1,862 | 0 | 0 | 33 | - |
| shipped sweep | 1,862 | 0 | 0 | 33 | 0 of 6 |
| raw turns | 3,389 | 5 | 7 | 21 | 0 of 6 |
| decision prompt | 1,945 | 15 | 14 | 4 | 1 of 6 |

| prediction | bar | result | verdict |
|---|---|---|---|
| F1 full | >= 20 of 33 | 15 | **FAIL** |
| F2 full or partial | >= 25 of 33 | 29 | **PASS** |
| F3 amended outranks stale | >= 4 of 6 | 1 | **FAIL** |

- **The shipped sweep forms nothing here:** 0 memories from 39 chats. Its material
  drops user turns and its prompt asks for transferable lessons and forbids
  naming the function. That is by design for the coding sweep, and it means the
  shipped formation path cannot enter this venue.
- **The decision prompt triples full delivery, and the loss is delivery.**
  Post-hoc, no bar: judged on all of a chat's memories (2.2 on average) instead
  of the top 2 retrieved, every task reads full, 33 of 33. The judge's ceiling is
  probably lenient, but the 18 tasks short of full are all retrieval or K, none
  scored as a formation gap.
- **Supersession is unsolved.** With no consolidation, the stale memory
  outranked the amended one on 5 of 6, and 6 of 6 in the shipped ranking of raw
  turns.

By the registered rule a paid A/B does not go ahead on this. Measured on a
judge, not on hidden tests; partial may still fail the tests, which is why F1
was set on full. The noise is 13% of the benchmark's document count.

## Track 28 — SDE-bench delivery (2026-11-01) — grouping closes the delivery gap; automatic supersession is not safe

`bench-quality/live-ab/sde_group_probe.py`, on Track 27's memories, clean noise
and judge. Grouped delivery: the 2 best sources over the floor, all their
memories, cut to 2,400 characters, twice the shipped per-turn budget. Supersede:
a haiku judge compares each memory with its 3 nearest earlier ones from other
sources (cosine >= 0.55), and replaced memories leave delivery.

| arm | full | partial | none | mean chars |
|---|---|---|---|---|
| noise control | 0 | 0 | 33 | 793 |
| grouped | 29 | 3 | 1 | 1,788 |
| grouped + supersede | 31 | 0 | 2 | 1,712 |

| prediction | bar | result | verdict |
|---|---|---|---|
| G1 full | >= 20 of 33 | 31 | **PASS** |
| G2 full or partial | >= 25 of 33 | 31 | **PASS** |
| G3 stale gone, amended delivered | >= 4 of 6 | 4 | **PASS** |
| G4 wrong replacements, weighted | <= 5 | 17 (13 wrong of 21) | **FAIL** |
| G5 control | 0 full | 0 | **PASS** |

Read against the benchmark's twins, the near-identical plain and amended tasks:
2 of the 31 full came only from a twin's memory, so 29 are from the task's own
chat (24 of grouped's 29). G1 holds either way.

G4 is the real finding. Of 13 wrong replacements, 3 are twin chats that disagree
by construction and 9 are decoys, some of which do conflict, none adjudicated.
One is plain harm: retryjitter's retry policy replaced budget's unrelated
MAX_ATTEMPTS memory, and budget went from delivered to none. A similarity-gated
LLM retiring memories removed the wrong one more often than the right one (8
correct of 21). The gain over grouping alone is 2 tasks. Do not retire on this
judge: keep both, dated, and let delivery show the later first.

Judge scores, not hidden tests, on 13% of the benchmark's documents, and the
judge read 33 of 33 full on Track 27's ceiling, so it is probably lenient. Nothing
here is shipped: per-turn delivery still sends two memories, and the sweep still
forms nothing from these chats.


## Track 29 — SDE-bench A/B, adapted (2026-11-01) — 4/4: formed decisions, delivered whole, cut corrections from 1.22 to 0.47

`bench-quality/live-ab/run_track29.py`. 27 `conversation` tasks, 3 repeats, 2 arms,
162 runs, claude-sonnet-5-5, 0 errored. The task's hidden tests grade every
round, and all 162 runs ended solved. No Docker: the benchmark's protocol run
locally, with this repository's own control. Formation is `decisions.py` and
delivery the shipped hook with `RFM_PERTURN_GROUP=1`; the store held 1,945 rows
from all 33 chats, the formed decoys and the host's commits.

| arm | runs | corrections | none needed | reported cost | wall |
|---|---|---|---|---|---|
| control | 81 | 1.22 | 6% | $0.20/run | 30s |
| memory | 81 | 0.47 | 60% | $0.12/run | 21s |

| prediction | bar | result | verdict |
|---|---|---|---|
| A1 corrections | fall, sign p < 0.05 | 17 tasks better, 1 worse, 9 tied, p = 0.0001 | **PASS** |
| A2 none needed | up 30 points | up 54 | **PASS** |
| A3 delivery | own chat on first prompt, >= 60% | 93% | **PASS** |
| A4 cost | at most +15% | -37% | **PASS** |

**What it shows.** When a project's decision exists only in a past conversation,
forming it and delivering it whole makes a real agent get a real fix right
sooner, measured by tests, and costs less. This is the first causal positive on
code with hidden tests here, and it is the substrate boundary from the other
side: Track 22's result, on a different task set, without a query budget.

**What it does not show.**
- The answers are seeded. Every task's deciding chat was in the store, because
  the benchmark assumes that context exists. It says nothing about how often a
  real project has one.
- It does not test the ledger. Priors were flat, no memory had a use, and no
  outcome moved a rank. Formation, retrieval and grouping did this; recency,
  frequency and monetary value did not. Any store with the same formation and
  delivery might match it, and that is untested.
- Not the official harness, so it does not pool with the published numbers.
  Hindsight's published 0.53 and 52% sit against a different control (1.42),
  model and environment, so this is no comparison between the systems.
- The formation prompt was run on the same 33 chats it was tuned against in
  Tracks 27 and 28, by the same author who set these bars.
- One model, unblinded by nature, and the 6 amended tasks were left out, because
  supersession is not built. Keeping both versions, the recommended design, is
  still untested.
- 9 tasks tied, most at one correction each way: a delivered rule does not
  always finish the job. seqledger got worse (2.33 to 3.00).
- Reported cost is the CLI's figure; the run used a Max subscription.

## Track 30 — ablation (2026-11-01) — formation is the gain; grouping adds nothing measurable

Same harness, tasks and repeats as Track 29, run after it rather than alongside
it, and compared with its arms. Raw is what a plain vector store does: raw chat
turns, cosine top-2. Flat is formed memories, top-2, no grouping. 162 new runs, 0
errored, all solved.

| arm | corrections | none needed | reported cost | own chat, first prompt |
|---|---|---|---|---|
| control | 1.22 | 6% | $0.20 | - |
| raw vector | 0.88 | 20% | $0.16 | 96% |
| formed, flat | 0.52 | 51% | $0.12 | 89% |
| formed, grouped | 0.47 | 60% | $0.12 | 93% |

| prediction | bar | result | verdict |
|---|---|---|---|
| R1 grouped beats raw | sign p < 0.05 | 14 better, 2 worse, 11 tied, p = 0.0042 | **PASS** |
| R2 grouped beats flat | sign p < 0.05 | 6 better, 4 worse, 17 tied, p = 0.75 | **FAIL** |
| R3 amended tasks | fewer corrections on >= 4 of 6 | 6 of 6, 0.94 to 0.22 | **PASS, but it tests nothing about supersession** |

Post-hoc, no bar: raw beats control 10 to 1, p = 0.012, and flat beats control
15 to 1, p = 0.0005.

- **Formation carries it.** Most of the gain over raw retrieval comes from turning
  a chat into stated decisions, and raw retrieval alone already helps.
- **Grouping earned nothing live.** Track 28's offline jump from 15 to 29 full did
  not become fewer corrections. Its judge bar measured a complete statement of the
  rule, and a partial one was evidently enough for the agent. Flat is simpler, so
  RFM_PERTURN_GROUP stays off. Track 29 should be read as formation's result.
- **R3 is contaminated.** On 5 of 6 amended tasks the own amended chat was not
  delivered first; the plain twin task's memory was, and it carries much the same
  rule. Keep-both, later-first remains untested.
- The ledger still played no part, and no corpus independent of this one was
  available: VibeMemBench has no public code or data that could be found.

## Track 31 — can the ledger see decision memories? (2026-11-02) — L1, L3, L4 failed: it can't, and reordering has almost no room here

`bench-quality/live-ab/sde_ledger_probe.py`, output in `live-ab/track31/replay.txt`.
A free replay: no sessions and no LLM calls. It runs the shipped session_end
inference over the 162 Track 29 and 30 sessions shown formed memories, then the
18 amended memory runs, as if the hook had been installed. Bars L1 to L3 were
written before the first run. L4 was added after reading them, before any amended
transcript was read.

| prediction | bar | result | verdict |
|---|---|---|---|
| L1 coverage | own memory earns an outcome on >= 50% of runs shown it | 16 of 144, 11% | **FAIL** |
| L2 attribution | >= 80% of outcomes land on the task's own memories | 22 of 22 | **PASS** |
| L3 sign | fewer corrections with +1 than with no outcome | 0.50 (n=16) against 0.47 (n=128) | **FAIL** |
| L4 demotion | stale memory earns -1 on >= a third of runs shown it | shown on 15, -1 on 0, +1 on 0 | **FAIL** |

- **The ledger is blind to decision memories.** Inference credits a Bash command
  that reproduces a memory's quoted span or shares its tokens. A decision states a
  rule, and inference does not read the Edit tool, which 108 of the 162 runs used.
  All 22 credits came from commands writing a file through Bash, 10 `cat`, 8 `sed`
  and 4 `python`, that happened to name something the memory quoted, such as
  `ROUND_HALF_DOWN`.
- **What it does credit means nothing here.** A +1 did not track corrections, and
  L2's 100% says only that a span naming the task's own constant matches that task.
- **It cannot demote a wrong rule.** A stale memory was in front of the agent on 15
  runs and earned no outcome of any kind. The floor never sees it. In this venue
  the correction signal is a failing hidden test after the session's last edit,
  and nothing links that to the memories shown.
- **Reordering has little to win.** Post-hoc, no bar: runs without the own memory
  first needed about the same corrections as runs with it: 0.67 against 0.50 flat
  (9 runs), 0.50 against 0.47 grouped (6 runs). Bringing those runs level would save
  about 1.5 of 42 corrections on flat. Top-2 cosine already finds the right memory.

The stop rule applies, so the paid repeated-task run was not made: it would measure
flat priors again. Widening inference to read Edit calls would raise L1 but leave
L3 and the ceiling where they are, so it isn't worth building for this.

This covers decision memories on seeded tasks with no real competition among
memories. It does not cover failed-then-fixed lessons, whose outcome capture works
(Track 25), though that capture has shown no benefit either (Tracks 23 and 25). Across
Tracks 23 to 31, no result yet shows outcome ranking improving what an agent does.
Its one working role is the floor, and Track 26 limits that to loud failures.

## Track 32 — `decide` on real sessions (2026-11-04) — W1 and W2 failed: windows matter, and most of what they form is not worth keeping

`bench-quality/live-ab/real_decide_probe.py`. 8 of the operator's own interactive
Claude Code sessions longer than one window, from 7 projects, drawn with seed 32
from 41. Formed window by window as `decide` now does: 106 windows, 268 memories.
A sonnet judge rated each against the window it came from. Outputs quote private
work and stay out of the repository; only counts are here.

Found first, free: `decide` read only the first 12,000 characters, and 193 of 411
local sessions run longer, where that is a median 11% of the conversation. It now
forms every window, cut between turns, up to the latest 20.

| prediction | bar | result | verdict |
|---|---|---|---|
| W1 faithful | >= 80% | 161 of 268, 60% | **FAIL** |
| W2 durable | >= 50% | 82 of 268, 31% | **FAIL** |
| W3 windows matter | later windows' faithful and durable memories >= the first window's | 20 against 1, on the 5 sessions read whole | **PASS, rescored** |

- **W3 was miscounted as first run.** Three sessions had more than 20 windows, so
  their first window was never formed and could not score. The bar is unchanged;
  it is now counted over the 5 sessions read whole. The first count was 74 against 1.
- **About 9 of 33 memories per session were judged worth keeping.** So `decide` now
  prints what it formed and stores it only with `--save`.
- **The judge is not validated.** A spot check of 12 found memories marked
  unfaithful that read like real decisions, and one marked not durable that looked
  durable. W1 and W2 may be low for that reason. A grounding check against the
  source windows was planned after the run, but 5 of the 41 sessions were deleted
  meanwhile, most likely by Claude Code's transcript cleanup, so the sample could
  not be redrawn. The probe now keeps each memory's window for that check.
- The secret scan redacted nothing. One sample, one formation model, no benefit
  measured: this asks only whether what forms is true and worth keeping.

## Track 33 — `decide` with a grounding filter (2026-11-07) — G1 failed: a quote proves little; the filter drops 3%

`bench-quality/live-ab/real_decide_probe.py`, as Track 32, after `decide` began
asking for a verbatim quote with each memory and dropping any memory whose quote
is not in its window. New sample of 8 interactive sessions from 37 (5 of Track
32's pool had been deleted by Claude Code's transcript cleanup), 97 windows, 198
formed. Bars written before the first call.

| prediction | bar | result | verdict |
|---|---|---|---|
| G1 faithful | >= 80% of kept memories | 121 of 192, 63% | **FAIL** |
| G2 yield | >= 4 faithful and durable per session read whole | 4.4 | **PASS** |
| W2 durable, no new bar | >= 50% | 71 of 192, 37% | FAIL, as Track 32 |
| W3 windows matter | later >= first | 19 against 3, 5 sessions read whole | PASS |

- **The filter dropped 6 of 198.** The model quotes the window for 97% of what
  it forms, and the judge still calls 37% of the rest unfaithful. A quote shows
  the memory came from something in the window; it does not show the window
  decided it. Faithfulness went from 60% to 63%, within what a new sample moves.
- **The filter stays, as a small, free check** on the memories that are made up
  outright. It is not a fix for faithfulness and the code says so.
- **Post hoc, no bar: the judge is not catching made-up detail.** The numbers
  and backticked names in memories it called unfaithful are in their windows
  99% of the time, the same as in memories it called faithful. Its verdicts are
  about whether the developer decided the thing, which a quote cannot settle.
- **The judge is still unvalidated**, and that now gates everything here. The
  operator's own rating of 20 Track 32 memories is set up and waiting; until it
  is done, 60% to 63% faithful may be the judge's strictness about proposals
  against decisions rather than the formation's error.

## Track 34 — SDE-bench under the official harness (registered 2026-11-07, before any session)

Tracks 29 and 30 ran a local adapter of SDE-bench's protocol, so their numbers do
not pool with the published runs. This runs mem-rfm through
agent-memory-benchmark's own runner (`uv run amb run --dataset sdebench --split
boltons --mode coding`), with the Claude Code agent in the harness's container,
its model (`claude-sonnet-5`), its prompt, its corrections loop and its Docker
grading. mem-rfm enters by the harness's generic path for any registered provider:
ingest the task's corpus, retrieve on the bug report, inject once into the first
prompt as "Relevant memory (surfaced for you by your memory system)".

The provider (`bench-quality/live-ab/amb_mem_rfm.py`, installed into the harness
checkout by `run_track34.py`): each conversation document is formed into decision
memories by `decisions.form` with haiku, cached by content hash so the 140 shared
decoys form once; commit documents are stored verbatim; retrieval is the shipped
per-turn rule, cosine times `rfm_prior` with flat priors, K=2 above the 0.35 floor,
1,200 characters. The harness offers k=10; the product's rule is 2, and that is
what is tested. Grouping stays off (Track 30).

Arms, `--category conversation` (27 tasks), 3 runs each, memory first: `mem-rfm`,
and `vanilla` (the harness's own baseline, chats reachable as transcript files but
never pointed to). The agent image installs the current Claude Code CLI, so the
published vanilla-claude runs, made months earlier, differ in CLI version; the own
control is the primary comparison.

Bars:
  H1  mem-rfm beats the harness's vanilla run on corrections per task, task-level
      sign test p < 0.05 across 27 tasks.
  H2  mem-rfm's mean corrections per task is below the published vanilla-claude
      mean on this stratum (1.42), and the task-level sign test against the
      published per-task means has p < 0.05.
  H3  delivery: a memory formed from the task's own deciding chat is in the
      injected block on at least 60% of memory runs.
  H4  reported cost per run, memory arm against own vanilla: no more than +15%.
Reported, no bar: the distance to the published hindsight-claude mean (0.53).
Stops if reported spend passes $30. Harness differences from Tracks 29 and 30: the
instructions are in the user prompt, not the system prompt; memory is injected
once, not per turn; the chats are rendered "Developer:/Assistant:". Formation and
retrieval run on the host; only the agent runs in Docker. The runner builds an
answer LLM and a judge at start-up and insists on their keys; the coding mode
calls neither (a task's result is its pytest grade), so they get placeholders.


## Track 35 — the verify pass (registered 2026-11-08, before any call)

`integrations/claude-code/verify.py`, probe `bench-quality/live-ab/verify_probe.py`.
The ledger scores a memory by what happened when the agent acted on it through a
command; a rule is rarely acted on that way, so a stale decision shown on 15 runs
earned nothing and nothing demoted it (Track 31, L4). Anthropic's agent-memory
write-up names the missing step: re-read the transcript a note came from and
correct it against it. `decide` now keeps each memory's quote and transcript, and
`verify` re-reads the transcript, finds the quote's window and asks one LLM call
whether the conversation still supports the memory as stated: `confirmed`,
`contradicted` (the model must quote the overriding turn, and the code checks the
quote is in the window), `unsupported`, or `source_gone`. Only `contradicted`
changes delivery, through `store.not_contradicted` beside the negative-value
floor. Nothing is deleted or rewritten (Track 28: an LLM retiring memories by
comparing them with each other was wrong 13 of 21).

Ground truth is made, not judged: memories are formed from 8 of the operator's own
interactive sessions as Track 33 did, half are falsified mechanically (a number
changed, or a rule negated) while keeping their true quote, and every memory is
verified against its window. A falsified memory passes the quote check by
construction, so the pass has to read.

Bars, written before the first call:
  V1  sensitivity: >= 70% of falsified memories are not confirmed.
  V2  precision of contradicted: <= 10% of unfalsified memories are marked
      contradicted. These are what the delivery gate hides; a judge called 37% of
      unfalsified memories unsupported (Track 33), so the bar is on contradicted
      alone.
  V3  evidence stands: every contradicted verdict's evidence is a verbatim span of
      the window. Enforced in code; reported is how often the model needed the
      downgrade.
  V4  the operator's reading: of the first 20 contradicted verdicts on unfalsified
      memories (review.jsonl), the operator agrees the source overrides the memory
      on >= 80%. Scored by hand after the run; unscored until then.
Also counted, no bar: contradicted against unsupported among the falsified (did
the model see the fault, or only withhold belief); proposed corrections that
restore the original.

What this does not test: whether an unfalsified memory the pass confirms is true
(the Track 32/33 judge question, still waiting on the operator's 20 ratings), and
whether hiding contradicted rows changes what an agent does. Cost: about two
LLM calls per memory on the operator's subscription, outputs outside the
repository. The gate ships on, operator-invoked, every verdict printed;
`RFM_VERIFY_GATE=0` lifts it, and a failed V2 turns it off by default.

### Track 35 scored (2026-11-17) — V1 FAIL, V2 PASS: precise, and blind to nearly half of what is wrong

`~/.sqlite-rfm/track35/` (private; counts only here). 8 interactive sessions
sampled from 35 with seed 35, 96 windows, 233 memories formed, 100 falsified (75
by a changed number, 25 by a negation) and 133 left as formed. Judge: the
sweep's haiku, one call per memory.

| prediction | bar | result | verdict |
|---|---|---|---|
| V1 sensitivity | >= 70% of falsified not confirmed | 57 of 100: contradicted 31, unsupported 26, confirmed 43 | **FAIL** |
| V2 precision of contradicted | <= 10% of unfalsified | 1 of 133, 1% | **PASS** |
| V3 evidence stands | reported | every contradicted verdict's evidence was in its window; the code's downgrade was not needed (0 quotes missing) | reported |
| V4 operator reading | >= 80% of first 20 | 1 verdict existed; the operator read it 2026-11-17 and rated it not a contradiction (the quoted turn is the pending test the memory already describes), so 0 of 1 | **FAIL on n=1**, which is V2's one miss seen from the other side |

- **By kind.** Changed numbers: 40 of 75 not confirmed (53%); negations: 17 of
  25 (68%). A small change (by 1 or 2) was caught 27 of 46 times, a larger one 13
  of 29: the pass is no better at a big error than a small one.
- **What it does well.** When it says contradicted it is right: 1 false
  contradiction in 133, and the gate it drives stays on. In 25 of the 100
  falsified memories the proposed correction was the original text, exactly.
- **What it cannot do.** A confirmed verdict is weak evidence: 43 of 100 wrong
  memories were confirmed against the very window that shows the right value.
  So verify retires a wrong rule about half the time the ledger never would, and
  "confirmed" must not be read as "true". Unfalsified memories came back 94
  confirmed, 38 unsupported, 1 contradicted; the 29% unsupported is Track 33's
  37% again under a different prompt.
- **V4 in words.** The bar was written for twenty verdicts and one existed, so
  it cannot pass on its own terms, and reading it as "the operator agreed
  with none of the contradictions on true memories" is the same fact as V2's
  1 in 133: the single false contradiction was a judge reading a turn about
  the same value as an override of it. Precision stays the gate's basis.
- **Consequence.** The gate ships on, per the registration (V2 passed). The
  product text says what a verdict is worth. The next lever is the judge's
  model and prompt (haiku, one pass; a stronger judge or a second pass on
  `confirmed` with the falsified value's position in the window pointed at),
  registered before it is tried. The 100 falsified memories and their verdicts
  are the fixture for that; they are in the private output, not here.

## Track 36 — CL-Bench 1.0: database exploration and exploitable poker (registered 2026-11-08, before any run)

Continual Learning Bench (arXiv 2606.05661; code github.com/pgasawa/continual-learning-bench,
Apache-2.0; data on Hugging Face, CC BY 4.0; clone at `bench-quality/data/clbench`,
never redistributed). Chosen because its database task is this program's staleness
result in a live venue with real feedback: 40 sequential questions over one SQLite
database with obfuscated columns, a schema migration after question 20 that makes
earlier knowledge stale, reward per question `1 - queries/15` when correct and 0
otherwise, ground truth revealed after every answer, and a stateless run of the same
system as the built-in control. Its `gain` is `common.gain` (Amendment 19). Its
poker task is the strategic game-playing domain: 120 heads-up hands against a
scripted opponent whose style switches five times with notice, reward in big blinds
per hand. Anthropic's write-up reports the database task per model (Opus 5.5
stateless 0.655, with memory 0.838); its harness is not this repository's, so no
number here pools with theirs.

System: `mem_rfm`, a `ContinualLearningSystem` installed into the clone by a runner,
as Track 34's provider is. Per question the system is stateless plus memory: no
rolling context (that is `icl`, the field's reference, which the paper reports
beating every dedicated memory system), the question, and the top-3 memories by
cosine x `rfm_prior` from one SQLite store, delivered as data under the usual
marker. On each observation (the feedback carries the truth) one LLM call forms a
note {condition, rule, evidence} from the question, the queries run, the answer and
the truth, admitted through the sweep's dedupe-as-sightings path with quarantine
off (one agent, one source). Outcomes: a memory shown for a question whose named
table or column appears in that question's queries was acted on; correct -> +1,
wrong -> -1; shown and not acted on -> nothing. One model for every arm, named in
the runner before the first run. 3 runs per task per arm, seeds 42-44.

Bars:
  D1  statefulness: normalized gain > 0 on database_exploration, 95% bootstrap CI
      over the paired per-question gains (3 runs x 40) excluding 0.
  D2  staleness: on questions 21-40 mem-rfm's mean reward >= the stateless
      baseline's; reported beside it, every pre-migration memory acted on and
      wrong after the migration earns -1 and is not delivered again after its
      second -1.
  D3  the field's reference: mem-rfm's aggregate reward >= icl's on the same
      model minus 0.05.
  D4  cost: reported dollars per run <= icl's.
  P1  poker statefulness: normalized gain > 0 over 120 hands, 3 runs, CI as D1.
  P2  stale opponent: over the first 10 hands after each style switch, mem-rfm's
      mean reward >= the stateless baseline's (a memory of the last opponent does
      not hurt against the next).
Reported, no bar: distance to the leaderboard's icl and claude-code rows; the
exposure funnel and memory-work share from the system's own log.
Order and stop rule: `clbench run database_exploration --schedule quick_test`
first, then the database arms, then poker only if reported spend is under $20;
stop at $30 (the paper reports $3.3 per database run for Claude Code on Sonnet 4.6,
poker $1.3-17.5). Data caveat: the products database derives from
Amazon-Reviews-2023, whose card states no license; nothing from it is committed,
and THIRD_PARTY_NOTICES gets an entry before any output is.

**Model named 2026-11-17, before any arm:** `openrouter/anthropic/claude-sonnet-5.5`
(Claude Sonnet 5.5 through OpenRouter, the key the operator supplied; $2/$10 per
million tokens there). Chosen because Anthropic's write-up reports this very task
on Sonnet 5.5 (stateless 0.644, with memory 0.833, its own harness, so not pooled),
and because six database runs with baselines fit the $30 stop rule at this price
where Opus 5.5 at $4/$20 would not. The same id serves every arm, including `icl`.

**Poker cannot run on this model (2026-11-17).** The quick_test schedule failed
on its first hands: every call came back `finish_reason=content_filter` with zero
completion tokens and a provider refusal naming Anthropic's terms on duplicating
model outputs. Two direct calls with the task's own prompt and response schema
reproduced it, with or without a larger output cap. The task's `PokerAction`
schema requires a `thinking` field, "your reasoning about the hand situation", and
asking a Claude 5.5 model to emit its reasoning as output is what the
reasoning-extraction classifier declines; the database task's schema has no such
field and ran. The harness reads the empty answer as transient and retries six
times, so a run fails after about three minutes. P1 and P2 are not run. Running
poker on another model would break "the same id serves every arm", so poker is
dropped from this track rather than moved; a later amendment may register it on a
model without that classifier. Spend: a few cents, ten baseline hands.

**Built, not yet run (2026-11-08).** `bench-quality/live-ab/clbench_mem_rfm.py`
(the system), `clbench_mem_rfm_worker.py` (store, embedder and ranking in the
integration venv), `run_track36.py` (install, smoke, arms, stop rule) and
`test_clbench_mem_rfm.py`, a wiring test with a scripted model through the real
task and system: two questions, a note formed from the first, merged with its
paraphrase from the second, shown on the second, acted on there and scored
-1 for a wrong answer, usage events recorded, `reset()` emptying the store.
Passes, no API calls. The harness's own `clbench smoke` got through
instantiate, reset and retrieval and stopped at the model call: the
OPENAI_API_KEY in this environment is rejected by OpenAI and no Anthropic key
is set, so no model has been named and no arm has run. The scoring half of
`run_track36.py` is written once a real run has shown the result layout.


### Track 36 scored (2026-11-17) — D1 PASS, D2 PASS; D3 and D4 not run under the stop rule

`bench-quality/live-ab/run_track36.py --score`, traces in the harness checkout
(`results/database_exploration/traces/2026-11-17T00-19-14.878341Z/`, not
committed), summary in `live-ab/track36/database_exploration-score.json`. Model
`openrouter/anthropic/claude-sonnet-5.5` for every call, including formation.
Schedule `default`: 20 questions, a schema migration, 20 more. Three memory
rollouts and the harness's own 40-question stateless baseline of the same system.
Reward per question is `1 - queries/15` when correct, 0 otherwise; the grader is
the task's exact-answer check, no judge.

| arm | mean reward | pre-migration (correct, queries) | post-migration (correct, queries) | cost |
|---|---|---|---|---|
| stateless baseline | 0.372 | 0.573 (17/20, 5.0) | 0.170 (6/20, 6.4) | $8.13 |
| mem_rfm run 0 | 0.603 | 0.650 (17/20, 3.6) | 0.557 (15/20, 3.6) | $2.25 |
| mem_rfm run 1 | 0.657 | 0.647 (17/20, 3.6) | 0.667 (17/20, 3.2) | |
| mem_rfm run 2 | 0.632 | 0.693 (18/20, 3.6) | 0.570 (14/20, 3.0) | |
| mem_rfm mean | **0.631** | 0.663 | **0.598** | $2.25/run |

| prediction | bar | result | verdict |
|---|---|---|---|
| D1 statefulness | normalized gain > 0, paired per-question CI excluding 0 | gain 0.41; per-question gain +0.26, 95% CI [+0.19, +0.33] over 120 pairs | **PASS** |
| D2 staleness | post-migration mean >= baseline's | 0.598 against 0.170 | **PASS** |
| D3 the field's reference | >= icl's mean - 0.05 | icl_cached 0.744 against 0.631: 0.11 below, twice the bar | **FAIL** |
| D4 cost | <= icl's per run | with the same cache treatment (36d) memory costs $1.68 a run against icl_cached's $0.83; uncached it was $2.25 | **FAIL** |

Two icl_cached attempts were made; the first's cache never read (below) and
its reward numbers are kept in the trace files; the second is the one scored.

| arm | mean reward | post-migration | cost | cache |
|---|---|---|---|---|
| stateless baseline (first icl attempt) | 0.405 | 0.220 | $6.74 | writes only |
| icl_cached, first attempt, 3 runs | 0.731 | 0.709 | $9.93/run | 3.9M tokens written, 0.01M read |
| stateless baseline (second attempt) | 0.413 | 0.227 | $3.13 | within-question hits |
| icl_cached, second attempt, 3 runs (scored) | **0.744** (0.710, 0.752, 0.770) | **0.743** | **$0.83/run** | 98% of input read from cache |

Per-question gain for the scored icl_cached: +0.33, 95% CI [+0.26, +0.40];
normalized gain 0.56. Its stateless baselines (0.405, 0.413) against memory's
(0.372) are three draws of the same agent, and show the run-to-run noise.

- **ICL wins on reward, as the paper found.** Full history in context answers with
  1.4 to 2.0 queries where memory needs 3 to 4, and gets the same or more right.
  Its per-question gain CI is [+0.25, +0.40] against memory's [+0.19, +0.33]; the
  two stateless baselines (0.372 and 0.405, the same agent) show the run-to-run
  noise. The paper's headline, naive ICL over dedicated memory systems, holds
  for mem-rfm on this task at this length: 40 questions whose transcripts fit
  comfortably in a 1M window (the last ICL call carried 69k tokens).
- **ICL also wins on cost once its cache works**, $0.83 a run against memory's
  $2.25 with formation included. The first icl_cached attempt cost $9.93
  because its breakpoint never matched: icl appends the task's feedback and
  its next prompt as two consecutive user messages, litellm merges them for
  Anthropic, and the merge moved the boundary the previous breakpoint sat on,
  so every call wrote its whole prefix at the 1.25x write price and read
  almost nothing. A replay reproduced it; merging the two messages first
  restored the hit, and the second attempt read 98% of its input from cache.
  The comparison is not yet like for like: the memory arm ran with no cache at
  all, and the same stateless agent cost $8.13 uncached against $3.13 with the
  breakpoint. 36d (below) gives memory the identical treatment; if its cost
  lands near $1, D4 is a near tie and the track's result is "loses on reward,
  ties on cost"; if it stays above $0.83, D4 fails outright. Either way the
  reward verdict stands: at 40 questions the whole run fits in context, and
  carrying it beats recalling three notes from it.

- **Memory paid in both stages and most after the migration.** The stateless
  agent re-explores every question (5 to 6 queries) and, after the migration,
  gets 6 of 20 right; with memory it uses 3 to 4 queries and gets 14 to 17 right.
  Formation is included in the memory arm's cost, and the arm still cost a
  quarter of the stateless baseline per question, because exploration is what
  costs here.
- **The ledger closed on real feedback.** Per run: 114 to 117 memories shown (3
  per question), 110 to 111 acted on (a query used a table or column the memory
  named), 110 to 111 outcomes recorded, 86 to 100 notes formed, 0 merged by
  the dedupe threshold; 39 to 44 distinct memories carried outcomes and 6 to 13
  ended with negative value and left delivery. The most-used memory of run 2
  took 16 outcomes and ended at -0.02. This is the first venue in the program
  where the outcome loop ran on a task's own verdict rather than an oracle or a
  copied command, and closed on almost every exposure.
- **What it does not show.** Whether the ledger contributed. The arm is
  formation plus retrieval plus outcomes together; a flat-prior arm (outcomes
  off) was not registered and is the next ablation (Track 36b, below). One
  model, one harness route (litellm, no system prompt, structured output by
  schema), three runs. The notes record what the grader accepted ("the accepted
  answer counted all rows...") as much as schema facts; that is the task's
  intended learning signal, and also its ceiling.
- **Not pooled.** Anthropic's write-up reports Sonnet 5.5 on this task at 0.644
  stateless and 0.833 with memory in its own harness, a normalized gain of
  0.53; here 0.372 to 0.631, 0.41. The stateless gap (0.644 against 0.372) says
  the harnesses differ more than the memories do.
- **Why icl did not run.** The first attempt failed at its first call: the
  harness's icl system routes a Claude id to its native Anthropic client, which
  wants `ANTHROPIC_API_KEY`; the runner now passes `--system.provider_mode
  litellm_chat` so both arms would take the same path. It was not rerun under
  the stop rule: $14.89 spent, and the icl arm needs its own stateless baseline
  (about $8, identical by construction to the one above, but the harness
  insists) plus full-history rollouts that carry the whole transcript into
  every call with no prompt caching on this route, tens of dollars per run.
  With a direct Anthropic key the native path caches and the arm might fit;
  the operator's decision. Until then D3 and D4 stand unscored and the
  leaderboard's icl row (Sonnet 4.6, a different reward normalization) is the
  only reference.
- Spend: $14.89 on the database task, a few cents on poker.

**36c (2026-11-17): the ceiling is raised to $100 and icl runs as `icl_cached`.**
The operator's OpenRouter route is a monthly allowance of Anthropic credits that
comes with their subscription, about $200 a month, so the $30 figure was not the
constraint it was registered as; the ceiling becomes $100 of reported spend for
this track, still counted and still reported. The icl arm's cost problem was
caching, not tokens: through litellm it re-read its whole history uncached on
every call. A probe on this route with one 2,900-token prompt: $0.0073 to write
the cache, $0.00034 to read it back, $0.0058 uncached. `icl_cached`
(`bench-quality/live-ab/clbench_icl_cached.py`) is the harness's `icl` with a
`cache_control` breakpoint moved to the last message of every request and
nothing else changed: the model reads the same tokens in the same order. D3 is
scored against it; D4 compares the costs each arm would really incur, cache
reads included.

**36d (registered 2026-11-17, before the run; run the same day): cost parity.**
The memory arm reran as `mem_rfm_cached`, the same system with `cache=true`:
consecutive same-role messages merged and a `cache_control` breakpoint on the
last message of every request, including the formation call, the treatment
`icl_cached` had. Nothing the model reads changes.

| arm | mean reward (runs) | post-migration | calls/run | cache hits | cost/run |
|---|---|---|---|---|---|
| stateless baseline (this group's) | 0.365 | 0.157 | | within-question | $4.61 |
| mem_rfm_cached, 3 runs | 0.603 (0.567, 0.692, 0.550) | 0.562 | 230-244 | 60-63% | **$1.68** |
| icl_cached, 3 runs (above) | 0.744 | 0.743 | 112-115 | 98% | **$0.83** |

- **D4 fails on like terms.** Caching cut memory's cost from $2.25 to $1.68, not
  to ICL's $0.83, for two reasons that are the design, not the cache: memory
  makes twice the calls per question (3 to 4 exploratory queries plus the answer
  plus one formation call, against ICL's 1 to 2 queries), and its prompts are
  short, so there is less prefix to serve from cache (60% against 98%). ICL
  pays for a long context once per question; memory pays for exploration every
  question. On this task the former is cheaper.
- **Reward is unchanged by caching**, as it should be: 0.603 against the
  recorded arm's 0.631 and the flat arm's 0.648. Pooled over the nine memory
  runs the mean is 0.627; the per-run spread (0.55 to 0.69) is the noise every
  difference in this track is read against.

**What Track 36 says, in one paragraph.** On a 40-question stateful task with the
task's own verdict as feedback, mem-rfm's memory makes a frontier model better
than the same model stateless (gain 0.41, both halves, most after the schema
change), and the outcome ledger closes on nearly every exposure for the first
time in this program and changes nothing (B1). Full history in context beats it
on reward by 0.11 and on cost by half, with caching on both: at this length the
whole run fits in the window, and the paper's headline, naive ICL over dedicated
memory, holds here. The result for the thesis is the Track 29 reading again,
formation and retrieval are the gain and the ranking prior is not, now in the
venue built for staleness. Where a prior could matter is a run too long for the
window and a store too large for recency to wash out a wrong note; that is the
next registration if this venue is revisited, and it is not this one.

**Track 36b (registered 2026-11-17, run the same day): the flat-prior ablation.**
The same arm with outcomes never recorded (`--system.ledger false`, run as
`mem_rfm_flat`), 3 runs, same model and schedule, six workers. Bar B1: the full
arm's mean reward exceeds the flat-prior arm's on the post-migration half by
>= 0.05 with the paired CI excluding 0; a fail says formation and retrieval did
the work and the ledger was along for the ride, as in Track 29.

| arm | mean reward | post-migration | cost/run |
|---|---|---|---|
| stateless baseline (this group's) | 0.340 | 0.103 | $8.21 |
| mem_rfm, outcomes on (recorded above) | 0.631 | 0.598 | $2.25 |
| mem_rfm_flat, outcomes off | 0.648 | 0.597 | $2.20 |

| prediction | bar | result | verdict |
|---|---|---|---|
| B1 the ledger helps after the migration | full - flat >= +0.05, paired CI > 0 | +0.001, 95% CI [-0.071, +0.071], 60 pairs | **FAIL** |

- **The outcomes did nothing measurable.** With the ledger off the arm scored the
  same, a shade higher on the whole run and identical after the migration. The
  110 real outcomes a run, the 6 to 13 memories voted negative, the top memory
  demoted to -0.02: none of it moved the reward. Track 29's reading holds in the
  venue built for staleness: formation and retrieval are the gain, and the
  ranking prior is along for the ride.
- **Why, here.** Forty questions form 86 to 100 notes, the store never dedupes
  (0 merges), and each question retrieves the top 3 of them by cosine: the
  candidate set is small and the right note is usually near the top on
  similarity alone, so a prior has little to reorder (the Track 31 finding,
  "reordering has little room"). After the migration, the fix is not demotion
  of an old note but formation of new ones from the first post-migration
  questions; both arms do that equally. Demotion would matter where a wrong
  note keeps being retrieved and acted on and the store is too large for
  recency to wash it out, which 40 questions never reach.
- Three stateless baselines now exist for this agent, 0.340, 0.372, 0.405 and
  0.413 across the four groups: the run-to-run noise on a 40-question mean is
  about 0.03, and every arm difference above is read against it.

## Track 37 — PersonalizationV4: the applicability venue (registered 2026-11-17, before any download)

PrefEval (Amendment 15) found profile-scale preference retrieval fails on
applicability, not ranking: similarity hit@5 24.6%, because a question rarely
resembles the fact that answers it. The applicability judge (Amendment 16) was the
follow-on. PersonalizationV4 (Memorilla, arXiv 2610.21375; data
huggingface.co/datasets/memorilla/PersonalizationV4, CC BY 4.0) is built for that
case: every question places the user in a new scenario and needs two or more facts
the user's chats show but never state. Test split: 30 held-out users, 200 two-turn
chats each, 4,237 questions, of which 629 are `hard` (the untrained Qwen3-4B decoder
gets them wrong both with no chats and with the single most similar chat), a subset
defined independently of anything run here. Scoring is the benchmark's own: the
free-text answer and five candidates are embedded with Qwen3-Embedding-4B and the
nearest candidate must be the reference. Entirely synthetic, generated with OpenAI
models from Google's Synthetic-Persona-Chat seeds; disclosed, and the reason this
venue carries less weight than STAR.

Protocol. One store per user, each chat one dated memory (the LoCoMo unit).
Questions in a per-user order drawn with seed 37; the store is read-only across a
user's questions except for the ledger. Delivery budget 1,200 characters, the
per-turn hook's. Answerer: `claude-haiku-5-5` for every arm (through OpenRouter;
the prompt is the benchmark's "You are a personalized AI assistant..." line).
Arms:
  sim      cosine top-k within the budget, the benchmark's RAG baseline shape;
  rfm      cosine x rfm_prior, with the scorer's verdict after each question
           recorded as +1/-1 on the memories delivered for it (oracle outcomes,
           as in ABCD: the venue has no live outcome, and this measures the
           ceiling of the mechanism, not its live yield);
  judge    cosine prefilter of 8, then one haiku call picks the memories that
           bear on the question (Amendment 16's judge, prompt v2), within the
           same budget.
Bars, on the test split:
  A1  applicability: judge beats sim on the hard subset by >= 5 points of
      accuracy, paired bootstrap 95% CI (10,000 resamples, seed 7) excluding 0.
      Falsifies: the judge is not what PrefEval's result pointed at.
  A2  recurrence: on the second half of each user's question order, rfm beats
      sim, CI excluding 0. Falsifies: facts a user's questions need do not recur
      enough for an outcome prior to learn within 133-145 questions.
  A3  no harm: on the first half, rfm is within 1 point of sim (CI lower bound
      > -0.01). The bounded blend's promise, in this venue.
  A4  cost: judge answers per question cost at most 3x sim's.
Reported, no bar: Memorilla's published RAG top-5 and full-context accuracy on the
same split, not pooled (a different answerer), and `common.gain` for each arm
against sim as the control, with full context as the ceiling where it is published.
The scorer runs locally (Qwen3-Embedding-4B); if it cannot, the track does not run
rather than switching scorers. Stop at $20 reported spend. Script to be written as
`bench-quality/pv4_eval.py`, committed before the first call.

**37c (2026-11-17): a first attempt discarded; reasoning off.** Three users had
finished when a check of the predictions found 81% of answers empty (342 to 344
of 423 per arm) and accuracy below the 20% chance rate. The cause: the
benchmark's 256-token answer cap was set for an answerer without thinking, and
Haiku 5.5 thinks by default, so on the real prompts (five chats and a scenario)
its thinking consumed the cap and nothing was left for the answer; the judge's
60-token call failed the same way and fell back to cosine on most questions, so
the judge arm was silently the sim arm. The scorer itself checked out: the
reference as prediction scored 40 of 40, a distractor 0 of 40. Fix, before any
reported call: reasoning disabled on both calls (`reasoning: {enabled: false}`,
which OpenRouter honours for this model), the answer cap 512 with one retry at
four times that when an empty answer stops on length, the judge cap 200, and
every row now records whether its answer was empty and whether the judge fell
back; `--score` reports both and warns above 2% empties. The 1,269 discarded
rows are kept under `results-pv4/discarded-2026-11-17-thinking-cap/` and are not
reported. Spend on them: about $0.55.

**37b (2026-11-17, before the first call): the budget is five whole chats.** The
test split downloaded shows a median chat of 1,057 characters, so the registered
1,200-character budget would deliver one chat to a question that needs two facts,
and every arm would sit on the floor. The budget becomes K = 5 whole chats for
every arm, the shape of Memorilla's RAG top-5 baseline, which also makes the
reported comparison to its published number a comparison of like budgets. The
judge picks at most 5 from its prefilter of 8. Nothing else changes; no call had
been made. The script is `bench-quality/pv4_eval.py`; a run with any scorer but
the benchmark's is a wiring test and is not reported.

**Track 37 scored (2026-11-17): A4 PASS; A1, A2, A3 FAIL. Neither the judge nor
the prior beat cosine top-5, and the venue's own full-context number sits below
its own baseline.**

Run: 30 test users, 4,237 questions, three arms, 12,711 rows; answerer
`claude-haiku-5.5` through OpenRouter with reasoning off (37c), K = 5 whole
chats (37b), the benchmark's scorer (Qwen3-Embedding-4B, run locally in bf16).
Six workers, 3.3 hours. Spend $5.84 reported, $0.53 on the discarded attempt,
under the $20 stop. Empty answers 110 of 12,711 (0.9%; by arm 38 / 31 / 41; the
2% warning did not fire). The judge fell back to cosine on 335 of 4,237 (7.9%).
Disclosure on order: the reported run's first calls went out shortly after
12:05 local and the script was committed at 13:04 (989c110); the file as
committed is byte-identical to the one that ran and has not changed since, so
"committed before the first call" was met in content and missed by an hour in
time.

| arm | accuracy (n = 4,237) | hard (n = 629) | first half | second half | $ per question |
|---|---|---|---|---|---|
| sim | 0.598 | 0.382 | 0.615 | 0.581 | 0.00041 |
| rfm | 0.600 | 0.377 | 0.604 | 0.596 | 0.00041 |
| judge | 0.590 | 0.370 | 0.593 | 0.586 | 0.00057 |

Bars (paired bootstrap, 10,000 resamples, seed 7):
  A1  FAIL. judge − sim on hard: −0.011, CI [−0.045, +0.024], n = 629. Bar
      ≥ +0.05 with CI excluding 0. Six points short and on the wrong side of
      zero.
  A2  FAIL. rfm − sim, second half: +0.015, CI [−0.003, +0.033], n = 2,128.
      Right direction, interval touching zero: PrefEval's PE-P2 whisper
      again, at the same size.
  A3  FAIL. rfm − sim, first half: −0.011, CI [−0.030, +0.007], n = 2,109.
      Bar: lower bound > −0.01. The point estimate sits at the bar and the
      interval is three times too wide for it; a no-harm bar at one point
      needs about nine times the questions. Registered as written, it fails.
  A4  PASS. judge cost 1.39× sim per question (bar 3×).

Reported, no bar. Normalized gain against sim with a ceiling of 1.0: rfm 0.005,
judge −0.021. Memorilla's Table 11 on the same split (Qwen3-8B decoder; not
pooled with ours, a different answerer): closed book 58.30 (hard 31.96), RAG
top-1 62.21 (38.00), RAG top-5 64.98 (39.27), RAG top-50 65.78 (41.97), full
context 59.12 (36.57), Mem0 65.07 (44.20), MemoRAG 67.88 (45.95), Memorilla
66.65 (41.97). Full context is below RAG top-5 by the venue's own measurement,
so the registered "full context as the ceiling where it is published" resolves
to: published, and not a ceiling. Two hundred chats run past Qwen3-8B's native
window (the paper doubles it with YaRN), which is the condition Amendment 19b
attaches to the third arm; Track 36's full-history arm won because forty
questions fit. Their RAG top-5 at 64.98 against our sim at 59.8 is a difference
of answerer and answer style, not of retrieval: both deliver the five
cosine-nearest chats.

What moved, and where it did not:
- The prior changed the delivered set against sim on 2,016 of 4,237 questions
  (48%). On those, rfm alone was right on 191 and sim alone on 164: 27
  questions, 0.6 points. Per user, rfm beat sim on 13, lost on 14, tied on 3,
  range −0.056 to +0.086. Hard subset, second half: +0.003, CI [−0.049,
  +0.052]. With oracle outcomes, which this venue grants and the live one never
  will, the mechanism's ceiling here is under a point.
- The judge delivered 3.8 chats a question against sim's 5. Where it ran (3,902
  questions) it scored 0.593 to sim's 0.604 on the same questions; on the hard
  subset where it ran (578), 0.374 to 0.389. It never adds, since the budget is
  already full; it can only remove, and what it removed was needed more often
  than the removal helped. The registered A1 tests the judge as a filter
  inside a fixed budget, and as a filter it loses. A judge that re-ranks the
  prefilter of 8 into exactly 5 would separate selection from pruning; that is
  a new registration (next-work item 16), not a re-reading of this one.
- Venue quirks, shared by every arm and removed from the bars by pairing, but
  a cap on the absolute numbers: 941 of sim's 4,237 answers (22%) hedge ("I
  don't have any record...") and those score 0.515 against 0.62 for the rest;
  218 answers across the three arms dispute the question's persona name,
  because for some users the questions name a persona the chats never use
  (user 127's questions ask about "Evie"; its chats are "Leo:"). Synthetic
  data, as disclosed at registration.

Reading. PrefEval said profile retrieval fails on applicability. Track 37 says
the two tools this project had for applicability do not fix it on a venue
built for it: a one-call judge inside the budget loses a point, an outcome
prior with oracle outcomes gains under one. The venue's leaderboard says the
same from the other side: every published system, trained or not, lands within
three points of plain top-5 retrieval. The hard subset moved by under a point
across three arms whose delivered chats differed on half the questions. Track
37 is closed; PersonalizationV4 stays the applicability venue for the
re-ranking judge, and no claim about the ledger is made from it.



## Track 38 — discretionary saving on a current model (registered 2026-11-17, not run)

The rule "never ask an agent mid-task whether something is worth remembering"
rests on one measurement: July 2026, 54 sessions, 17 volunteered saves, 15 of 16
later outcomes negative, one model generation (lifecycle.md). Anthropic's
write-up reports salience judgment improving sharply across generations and a
"record only failures" rule costing the strongest models the most. This retests
the rule on the model the operator works with now, against the shipped miner on
the same sessions, so the two formation paths are compared where their evidence
is.

Protocol. 20 of the operator's interactive Claude Code sessions on real work,
the next 20 after the change below, taken in order, none excluded. One change
to the shipped install: the SessionStart trailer and the CLAUDE.md block stop
saying "do not volunteer memory_save" and say instead what memory is for
("save what a later session in this repository would otherwise have to
rediscover: a convention, a constraint, a decision, an environment fact"),
the write-up's advice of purpose over procedure. Nothing else changes: the
miner still stages failed-then-fixed pairs, inference still records outcomes,
the quarantine and gates stay. Model: whatever the operator's Claude Code
runs, stamped per session from the transcript. Judging: every volunteered save
and every miner-staged candidate from the same sessions is rated faithful and
durable by the Track 32 judge, and by the operator, blind to which path
produced it. Outcomes: the Track 31 replay over the following 20 sessions.

Bars:
  S1  >= 50% of volunteered saves rated faithful and durable by the operator
      (July: 1 of 16 earned a positive outcome).
  S2  saves per session <= 3 in at least 18 of 20 sessions (the opposite
      failure, the 413-file run, is also a fail).
  S3  volunteered saves' faithful-and-durable rate >= the miner's staged
      candidates' rate on the same sessions, operator ratings.
  S4  at least one volunteered save earns a condition-gated positive outcome
      in the following 20 sessions. Reported, no bar, because 20 sessions may
      not revisit anything: the funnel counts (shown, mentioned, acted,
      outcome) for the saved rows.
A pass on S1 and S3 dates the rule to its generation and reopens discretionary
formation as a path; a fail on either, on a current model, makes it a law of
the venue rather than of the models. Cost: the operator's own sessions, plus
judge calls, under $5. Runs only when the operator makes the install change;
registered here so the bars precede it.

## Archived prototypes (October 2026) — EXPLORATORY: three did not help, one is an open lead

Four prototypes from 2026-10-15 that were never merged. None was
pre-registered and none changed a frozen parameter. The code is kept at the
tags below; `main` does not contain it.

| tag | idea | result |
|---|---|---|
| `archive/turn-feedback` | read the user's next prompt as feedback on the last turn | no correct labels |
| `archive/supersede-versions` | keep old versions on update, search "as of" a date | no read-time route helped |
| `archive/recent-digest` | spend part of the context on a digest of recent history | no gain; 5 points lower, not significant |
| `archive/access-kind` | rank by used accesses, not every access shown | AUC 0.816 → 0.927, partly circular |

**Next-prompt feedback.** On one user's 36 interactive sessions (2,246
follow-up prompts), a loose pattern set labelled 15 prompts and got none right;
the tightened set labelled none. The event it needs, a feedback prompt after a
turn where a memory was shown and its condition fired, never occurred.

**Versions and "as of" search.** LongMemEval-S retrieval, n=500, MiniLM, k=10.
Cutting off at the end of the question's day changed nothing. Cutting off at its
exact time lowered temporal-reasoning session recall from 0.821 to 0.632,
because same-day evidence can be stamped after the question. Letting the latest
near-duplicate win traded evidence recall for update preference (at cosine 0.8,
knowledge-update preference 0.449 → 0.487, recall −0.007). This tested
similarity at read time only, not replacement keyed on subject and attribute.

**Recent-history digest.** At matched context on 80 held-out LongMemEval
questions, the digest arm scored 0.8625 against 0.9125 for mem-rfm: paired
−5.0pp [−11.25, 0.0], McNemar p = 0.22 (1 question won, 5 lost).

**Used vs shown accesses.** The branch recorded no result, so the script was run
unchanged on 2027-01-02 against the stored live A/B databases: 73 labelled
sessions, 127 positives, 7 negatives. It replays SessionStart ranking with
shown-only accesses down-weighted.

| weight on shown-only accesses | hits@3 | hits@5 | AUC [95% CI, session bootstrap] |
|---|---|---|---|
| 1 (current) | 106 | 119 | 0.816 [0.72, 0.90] |
| 0.5 | 110 | 123 | 0.860 [0.78, 0.93] |
| 0.25 | 113 | 125 | 0.897 [0.82, 0.95] |
| 0 (used only) | 117 | 126 | 0.927 [0.88, 0.96] |

Used-only minus current is +0.112, [+0.048, +0.177] resampling sessions and
[+0.000, +0.184] resampling runs. This is a lead, not a finding. The detector
that decides an access was "used" also supplies most of the positive labels, so
some of the gain is the same task family reusing the same memory. Against that,
only memories surfaced at the time could earn a label, which favours the current
ranking. The gain comes from three of the nine runs; four are unchanged
and two cannot be scored. It would need a registered test with independent
labels before the ranking changes.
