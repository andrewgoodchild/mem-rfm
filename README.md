# mem-rfm

mem-rfm is long-term memory for coding agents, and the measured record
of when such memory pays. The whole thing is one SQLite file and a
pure-Python scoring engine; an MCP server and three hooks make it
drop-in for Claude Code.

The answer, from a live program of pre-registered experiments: memory
pays when the agent cannot reach the answer by itself. On ordinary
repository work a capable agent reads or re-derives whatever a note
would tell it, and carrying the note costs wall-clock. Where the source
is out of reach it paid in both venues tested: organizational questions
behind a budgeted query tool (95 of 113 correct against 80, p = 0.001,
on the model that had headroom), and decisions that live only in past
developer chats, where forming those chats into stated rules cut the
corrections an agent needed from 1.22 to about 0.5 per task (SDE-bench,
this project's own adapter, one model, not yet replicated). And it has to
beat the plain alternative: on a 40-question database task (CL-Bench) memory
lifted reward from 0.37 to 0.63 over a stateless agent, but keeping the full
history in context reached 0.74 at half the cost, because that run still fit
in the window.

The working part is formation: turning a session into the decisions it
reached, with their exact values. `mem_rfm_cli.py decide TRANSCRIPT`
does that for one session and prints what it formed, for you to keep
with `--save`; the SessionEnd miner stages failed-then-fixed commands for
review, and the opt-in sweep extracts on its own.

Under it sits the engine the project is named for. Marketing's **RFM**
analysis scores customers on recency, frequency and **m**onetary value;
mem-rfm scores a memory on recency and frequency, which are **ACT-R**'s
base-level activation `ln(Σ tᵢ^−d)`, and on **measured outcomes**, a
signed per-memory record of whether acting on it helped or hurt. That
third axis was the original thesis, and it has earned a narrower place.
With oracle feedback it retires stale facts well; with the feedback a
live loop really gets, no experiment has yet shown it changing what an
agent does. Read it as a floor that keeps a memory which has visibly
failed from coming back, not as the source of the gains above.
**[The full model →](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/theory.md)**

## How it works

A memory is a row: some text, the condition it applies to, and the
ledger it has earned.

```
content:         setuptools 82 no longer ships pkg_resources, so `import xarray`
                 fails in this venv. Workaround: add a pkg_resources shim to
                 PYTHONPATH.
condition_class: pkg_resources        <- the error that means this applies
value_score:     0.40  (4 outcomes)   <- earned, not assigned at write time
```

Retrieval multiplies similarity by that earned prior; every retrieval
records an access, and the outcome (did it help?) scores it. **No LLM at
rank time by default:** the prior is one indexed row read, and session-start
injection ranks on it alone. Search adds a local embedding model.

```sql
SELECT id, content,
       max(1.0 - vec_distance_cosine(embedding, :query), 0) * rfm_prior(id) AS score
FROM rfm_memories ORDER BY score DESC LIMIT 5;

SELECT rfm_record_access(42);        -- memory 42 was retrieved
SELECT rfm_record_outcome(42, 1.0);  -- ...and it helped (-1.0 if it didn't)
```

`rfm_score(id)` is the raw prior in [0,1]; `rfm_prior(id)` is the
bounded blend `(1−β) + β·rfm_score(id)` you multiply into a ranking, so
the prior can adjust an order without overwhelming it. Compose with
`rfm_prior`; inspect with `rfm_score`. (`vec_distance_cosine` above comes
from [sqlite-vec](https://github.com/asg017/sqlite-vec); the engine
itself needs nothing beyond the standard library, and any similarity
source works.)

In Claude Code the loop runs itself: every stage has a cheap in-session
path and a harness-owned path that does the real work:

| stage | you, in-session | the harness, post-hoc |
|---|---|---|
| **Formation** | `memory_save` on "remember this"; `decide TRANSCRIPT` forms a session's decisions, kept with `--save` | SessionEnd mines failed→fixed command pairs from the transcript; `/memory-review` ratifies |
| **Retrieval** | `memory_search` | SessionStart injects the top-3 by `rfm_score` |
| **Outcome** | `memory_feedback` when a memory surprises | inferred from what the session acted on, at session end; a `+1` lands only if the memory's named condition fired |
| **Retention** | `memory_delete` on "forget that" | idle never-useful memories are pruned; proven ones never are |

Read against Anthropic's five-layer picture of agent memory (transcripts,
notes, representations, injected context, and an offline "dreaming" pass),
that table is the promotion rule for the injected layer, made mechanical
and earned: a memory reaches a session by recency, frequency and signed
outcomes, never when the ledger has voted it down or its own source
contradicts it. The last gate is the newest. `mem_rfm_cli.py verify`
re-reads the transcript a formed memory came from and marks it confirmed,
contradicted or unsupported, because a rule is rarely acted on through a
command and the ledger never sees it (Track 31). Track 35 measured the
verdicts: `contradicted` raises few false alarms (1 of 133 unaltered
memories), so it alone gates delivery, but it is no net: of 100 falsified
memories it hid 31, called 26 unsupported and confirmed 43.

There is also an **ungated alternative** to the review step. `sweep.py`
runs continuously, from cron or a hook, doing one cheap LLM extraction
per transcript against a configurable ontology.

Removing the human reviewer means the jobs review was doing have to be
done structurally. A near-duplicate of an existing memory becomes a
sightings count on that row rather than a new row, so recurrence is
captured instead of discarded. A **two-sighting quarantine** replaces
human judgment as a poisoning defence: a memory is not injectable until a
second independent origin produces it, so one poisoned transcript is
insufficient by construction, and neither is a README read in every session
of one repository. A poisoned source that names a condition the sessions
really hit still gets through; the outcome floor is what stops that one, and
its live path is narrow: a `-1` has landed live only when the agent ran the
harm and it failed visibly, and agents skipped a legible harm 4 times in 4
(Track 26).
A hard cap bounds the store,
and an outcome judge scores memories only against conditions that
actually fired.

Replayed over the transcripts that once built a fake 17-outcome ledger,
it captured the right facts, consolidated 22 paraphrases into 2 rows,
and awarded that ledger zero credits (RESULTS.md, Tracks 18b–19).

**[The full lifecycle, and who decides at each stage →](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/lifecycle.md)**

## What it's for, and what it costs

When someone says ChatGPT "really knows me," that is memory doing its
easiest job. It is holding facts that live nowhere else: that you are
vegetarian, that you want short answers, what you are building. Nothing
in your environment remembers those for you, so writing them down is
pure gain, and you feel it in every reply.

Coding agents are the opposite case. The facts a coding memory would
hold, such as build quirks, dependency pins and environment
workarounds, are already written down in the repository the agent can
open and read. A stored note is competing with a source the agent can
simply consult. That difference is what decides whether memory pays
here, and it is the finding this project spent its live program
measuring ([memory-types.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/memory-types.md) maps the full
taxonomy). Two questions follow.

**Does having the store make the agent better at its job?** Only when
the agent could not have found the answer by itself. In about twenty
pre-registered experiments on real bug-fixing, memory did not help at
all: a capable agent simply reads the repository, so a stored note about
a build quirk saves nothing, and carrying it costs roughly 25% in extra
wall-clock. Change one thing, though, and the picture inverts. Put the
information somewhere the agent cannot read (behind a rate-limited
search tool rather than files on disk) and the same memories produce a
large improvement: 95 of 113 questions answered correctly against 80,
across 38 paired sessions, p = 0.001.

That result is model-dependent, and the way it fails to replicate is
the most useful part of it. Repeat the same experiment with a stronger
model and the control arm answers 89 of 113 by itself, so the same
memories add 5 questions instead of 15 and the advantage stops being
significant. A second venue sits on the same side of the boundary:
decisions that exist only in past developer chats (SDE-bench's conversation
tasks, run through this project's own local adapter of its protocol, one
model). Formed into stated decisions, those chats cut the corrections an agent
needed from 1.22 to about 0.5 per task, against 0.88 for the raw chat turns in
a plain vector store (Tracks 29 and 30). That gain came from formation, not
from the outcome ranking, which played no part, and it has not been replicated
independently. Memory buys the most where the agent has the least room to
help itself, whether that room is closed by better access or by a more
capable agent. So the question to ask before adopting this is not "is my
agent smart enough" but "can my agent already reach this information?"

**Does the ranking surface the right memory?** Yes, where the work
repeats. The clearest case is a fact that goes stale: revise the eight
busiest procedures halfway through a 3,000-call support corpus, and
1,500 calls later the outcome scores have pulled the dead versions down
to 0.56 hit@1 while plain similarity search is still recommending them
at 0.20. That result depends on getting honest feedback about what
helped, which is harder than it sounds. This project's own scoring was
fooled for weeks: an agent that copies a suggested command and succeeds
looks like proof the memory helped, even when the problem the memory
warns about never came up. A memory now earns credit only in sessions
where the situation it describes actually occurred. Those 0.56 and 0.20 come
from oracle feedback. With the feedback the live loop really gets, no
experiment yet has shown the ranking changing what an agent does (Tracks 23
to 31), and it rarely sees memories that state a decision rather than a
command (11% of runs, Track 31).

Every number, every pre-registered prediction, the buys table, the
acquisition measurement, and the full registered results table
are in **[findings.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/findings.md)**; the complete per-track ledger
is `bench-quality/RESULTS.md`.

**[All findings, and everything that died along the way →](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/findings.md)**

## Status

A research artefact with a working integration. The engine, schema and
Claude Code hooks are tested and stable, and the experimental record is
the point of the project as much as the code is. Treat it as something
to read, measure against, and borrow from rather than a supported
product.

**What leaves your machine:** nothing, by default. No service, no API
key; the store is a local file and the embedding model runs locally. The
exceptions are opt-in: the continuous formation sweep and its outcome
judge call a cheap LLM, which means transcript excerpts go wherever that
model runs; `mem_rfm_cli.py decide` sends the transcript you point it at;
`mem_rfm_cli.py verify` sends each checked memory with the part of the
transcript it came from; and `RFM_PERTURN_JUDGE=1` sends your prompt with the
candidate memories. Transcript text is sent as it is: credentials are redacted
when a memory is stored, not before a model call. Default ranking never calls
an LLM.

## Installation

Python 3.10+ with its bundled sqlite3 (≥ 3.35), nothing to compile:

```sh
pip install mem-rfm            # one stdlib-only module; imports as mem_rfm
```

```python
import sqlite3, time, mem_rfm
db = sqlite3.connect("memories.db")
mem_rfm.register(db)
db.execute("SELECT rfm_init()")

db.execute("INSERT INTO rfm_memories (content, created_at) VALUES (?, ?)",
           ("pytest needs `-p no:randomly` in this repo", time.time()))
db.execute("SELECT rfm_record_access(1)")        # we retrieved it
db.execute("SELECT rfm_record_outcome(1, 1.0)")  # it helped
db.commit()                                      # or none of it is kept
print(db.execute("SELECT rfm_score(1)").fetchone()[0])   # 0.866...
```

That gives you the engine and the `rfm_*` functions. The similarity half
of the ranking query at the top of this file is yours to supply: add
`sqlite-vec` (`pip install sqlite-vec`) for `vec_distance_cosine`, or
multiply `rfm_prior(id)` into whatever retriever you already have.

For Claude Code, the MCP server with local embeddings, plus the hooks
that run the lifecycle table above (3.12 is what the venv is tested on;
3.10+ works):

```sh
cd integrations/claude-code && uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python mcp sqlite-vec fastembed numpy
.venv/bin/python smoke_test.py     # 39 checks over a real stdio launch
claude mcp add -s user rfm-memory -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
.venv/bin/python install_hooks.py  # injection, transcript mining,
                                   # inferred outcomes, /memory-review
# optional, ungated formation instead of /memory-review:
#   .venv/bin/python sweep.py      # cron/hook; see docs/lifecycle.md
```

Every save, search, and outcome is logged to `rfm-log.jsonl` beside the
database; `log_stats.py` turns the log into the numbers that decide
whether it is working for you. **[Full API and configuration →](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/api.md)**

## Documentation

| | |
|---|---|
| [theory.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/theory.md) | the model: Belady, ACT-R, and the outcome axis |
| [memory-types.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/memory-types.md) | the taxonomy, what ChatGPT users actually meet, and what an agent needs |
| [lifecycle.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/lifecycle.md) | formation to retention: who decides at each stage, and why |
| [findings.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/findings.md) | when memory helps and when it doesn't, in full |
| [landscape.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/landscape.md) | how this compares to the other memory systems, dated |
| [api.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/api.md) | functions, config, schema, MCP server, repo layout |
| [methodology.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/methodology.md) | pre-registration, corrections, known limits |
| [team-memory.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/docs/team-memory.md) | the team exploration, and why it stopped |

Also: `PROTOCOL.md` (pre-registrations, amendments 1–19),
`bench-quality/live-ab/REVALIDATION.md` (the registered live tracks), and
`bench-quality/RESULTS.md` (the complete ledger).

## License

[Apache-2.0](https://github.com/andrewgoodchild/mem-rfm/blob/main/LICENSE). Datasets are downloaded, never redistributed;
provenance and terms in [THIRD_PARTY_NOTICES.md](https://github.com/andrewgoodchild/mem-rfm/blob/main/THIRD_PARTY_NOTICES.md)
(note LoCoMo is CC BY-NC).
