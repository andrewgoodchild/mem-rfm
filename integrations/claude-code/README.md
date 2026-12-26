# mem-rfm memory for Claude Code

Persistent, outcome-ranked memory as an MCP server. Searching a memory records
an access (recency + frequency); telling it whether the memory helped records
an outcome (value). Ranking = clamped similarity × `rfm_prior(id)` (the frozen bounded composition), all
local — no API keys, one SQLite file.

## Setup

One command (needs `claude` and `uv` on PATH; idempotent, backs up every
file it changes to `<file>.bak-rfm`, `--dry-run` prints the plan):

```sh
python3 integrations/claude-code/mem_rfm_cli.py setup    # venv, store, hooks, MCP, smoke test
python3 integrations/claude-code/mem_rfm_cli.py doctor   # read-only; READY or FAILED <CODE>
```

Both end in `READY` or `FAILED <CODE>` (`HOST_BINARY_MISSING`,
`UV_MISSING`, `VENV_MISSING`, `DEPS_MISSING`, `STORE_NOT_WRITABLE`,
`SETTINGS_INVALID`, `HOOKS_STALE`, `MCP_MISSING`, `MCP_INVALID`,
`MCP_REGISTER_FAILED`, `PREFLIGHT_FAILED`). The MCP server is registered
through `claude mcp add`, never by editing `~/.claude.json` directly.
`test_setup.py` exercises it against a temporary HOME with a stub `claude`.

The same steps by hand:

```sh
cd integrations/claude-code
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python mcp sqlite-vec fastembed numpy

# check it actually works before wiring it in
.venv/bin/python smoke_test.py

# register with Claude Code (user scope; use -s project for one project):
claude mcp add -s user rfm-memory -- \
  "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

`smoke_test.py` launches the server as a subprocess and speaks MCP over
stdio, the way Claude Code does, then exercises every tool against a
temporary database. That is deliberately not an in-process test: the tool
bodies can be perfectly correct while the server fails to start or ships no
output schemas. It runs green on both recent mcp 1.x (tested on 1.28; the
structured-output surface the server relies on needs ≥ 1.10) and 2.x —
worth knowing, because 2.0 removed the module the server used to import and
moved tool handlers onto a worker thread, and only a real launch showed
either.

Tools exposed: `memory_save`, `memory_search`, `memory_feedback`,
`memory_update`, `memory_get`, `memory_status`, `memory_list`,
`memory_delete`, `memory_export`. The tool
descriptions steer the model; durable capture is harness-owned — install
the hooks below instead of pasting capture instructions (`capture.md`
predates them and remains only as A/B-kit documentation: the live pilots
measured agent-volunteered saves at 11 of 13 never earning an outcome). `memory_list`/`memory_export`
give full inspectability of what is remembered; `memory_delete` honors
"forget that".

## Other coding agents

Everything downstream of a finished session (outcome inference, the
correction miner, the sweep) reads a normalized `Session` from
`transcripts.py`: shell commands with their results, the memories the
session was shown, and the assistant's prose. Only the Claude Code reader
exists today. Supporting another agent means two additions and no changes
downstream:

1. a reader in `transcripts.READERS` that turns its transcript into a
   `Session` (commands MUST keep their results — outcome inference is the
   pairing of a command with its outcome);
2. a row in `harnesses.py` naming its hook events, config style, timeout
   unit and payload field names. `install_hooks.py` and the hooks read the
   same row, and `test_harnesses.py` pins the invariants.

Hooks select their harness with `RFM_HARNESS` (default `claude-code`). A
harness whose transcript cannot be read still works MCP-only: search and
explicit `memory_feedback` keep training the ranking, and `session_end`
logs `readable: false` rather than an indistinguishable empty session.

## The formation loop (hooks)

`install_hooks.py` registers both hooks in `~/.claude/settings.json`
(idempotent; backs the file up first), maintains the fenced memory-usage
block in `~/.claude/CLAUDE.md`, and installs the `/memory-review` skill.
`--remove` undoes all of it.

- `hooks/session_start.py` injects the top-3 memories by pure `rfm_score`
  (no query exists yet — the RFM prior standalone) and never a memory whose
  outcomes sit negative. K=3 and prior-ranking were chosen by replaying a
  live pilot against outcome ground truth
  (`bench-quality/live-ab/eval_selection.py`); query-similarity ranking was
  evaluated there and rejected — it anti-selects the memories that
  transfer.
- `hooks/pre_tool_use.py` denies `memory_save`/`feedback`/`update`/`delete`
  when called from a subagent (hook input carries `agent_id` only there):
  a worker sees a slice of the task, so its lessons and verdicts are about
  the slice. Searches stay allowed. Subagent turns live in separate
  transcripts (`<session>/subagents/`) that `session_end` never reads, and
  the transcript reader drops `isSidechain` records in case one does.
- `hooks/session_end.py` mines the transcript for failed→fixed command
  pairs and stages them to `pending-memories.md` (ratified by
  `/memory-review`, never auto-saved) — each with a reconcile line naming
  its nearest stored memories and pending candidates (similarity,
  likely-duplicate mark) and the transcript range it came from, so review
  can skip or merge a restated lesson (`RFM_RECONCILE=0` turns it off) —
  and infers outcomes for memories the
  session acted on — so routine feedback costs no model turns; explicit
  `memory_feedback` is reserved for what inference cannot see.

## The rfm-live mod (prototype)

`mod/rfm-live` shows a memory beside the error that matches it and records
the outcome live, through `mod_bridge.py`. It is a research prototype, not
part of the install: nothing above registers it, and its only use is
loading it with `--plugin-dir` for an experiment. Track 23 tested it and
it did not help (`bench-quality/RESULTS.md`): +22.4% wall and no benefit.
Outcome capture works since Track 25 (3 of 4 live sessions, matching
`session_end`), but an outcome says the memory worked when used, not that
it was needed.

## Configuration

| env | default | |
|---|---|---|
| `RFM_MEMORY_DB` | `~/.sqlite-rfm/claude-code.db` | one DB = one memory scope |
| `RFM_EMBEDDER` | `sentence-transformers/all-MiniLM-L6-v2` | any fastembed-supported id (a sentence-transformers id outside that registry needs `pip install sentence-transformers`, which the install above does not include) |
| `RFM_PERTURN_GROUP` | off | with `RFM_PERTURN=1`: the 2 best sources, each with every memory of its conversation, latest first. No live gain over flat (Track 30) |
| `RFM_PERTURN_BUDGET` | `2400` grouped, else `1200` | per-turn delivery's character cap |
| `RFM_VERIFY_GATE` | on | `0` shows rows the verify pass marked `contradicted` again |

`mem_rfm_cli.py decide TRANSCRIPT` forms a conversation's decisions into
memories, with one LLM call per 12,000-character window of the conversation
(up to the latest 20, so a long session costs up to 20 calls and sends that
much of the transcript to the model). It runs only when you point it at a transcript,
and prints what it formed; `--save` stores it, and those rows skip quarantine, as a
`memory_save` does. Read before saving: on 8 real sessions it formed about 33
memories each, and a judge rated about a quarter of them both faithful to the
session and worth keeping (Track 32). Each memory carries a quote from the
session and is dropped if the quote is not there; that removes about 3%, no
more (Track 33). Formed memories cut
corrections from 1.22 to about 0.5 per task on SDE-bench's seeded conversation
tasks, against 0.88 for raw chat turns; grouping them added nothing measurable
(Tracks 29 and 30, `bench-quality/RESULTS.md`).
Decision memories rarely earn outcomes, 11% of runs in Track 31, so the ranking
does not learn from them and the floor will not demote a stale one. The check
that can is `mem_rfm_cli.py verify`: it re-reads the transcript each formed
memory came from (saved rows keep their quote and the transcript path), finds
the quote's window, and asks one LLM call per memory whether the conversation
still supports the memory as stated. Verdicts are `confirmed`, `contradicted`
(the model must quote the overriding turn, and the code checks the quote is in
the window), `unsupported`, or `source_gone` once Claude Code has deleted the
transcript. A check the model never answered writes nothing. A `contradicted` row leaves every delivery path; nothing is deleted
or rewritten, and a proposed correction is printed, never applied. `--all`
re-checks rows already verified; a `memory_update` clears the verdict. Track
35 measured the verdicts on 100 falsified memories: 1 of 133 unaltered
memories was marked `contradicted`, so the gate acts on it; it marked only 31
of the 100 wrong ones that way, and `confirmed` 43 of them, so it is not a mark
of truth. It reads only the quote's own window, so a reversal later in a long
session can be missed.

Remove with `claude mcp remove rfm-memory`. The database is plain SQLite —
inspect it with any sqlite3 client; scoring columns are plain REALs. Session-start
injection is capped at 1,500 characters (token bloat is a leading
abandonment cause for memory tools); `memory_save` rejects content over
4,000 characters, and `memory_export` truncates at 80,000. For a backup,
`mem_rfm_cli.py export FILE` writes every row, ledger and embeddings included,
as JSONL, and `mem_rfm_cli.py import FILE` restores it into an empty store.

## A/B testing vs Claude Code built-in memory

`ab/` is a self-experiment kit measuring the *incremental* value of mem-rfm
on top of Claude Code's built-in memory (which stays on in both arms):

```sh
# instead of `claude`, launch sessions with:
integrations/claude-code/ab/ab-claude --label "fix auth bug"
# arm assigned randomly (forced --arm sessions are excluded from stats by
# default). The rfm MCP config is generated from this checkout at launch.

# after accumulating sessions in both arms:
integrations/claude-code/ab/ab_stats.py
```

Both arms run `--strict-mcp-config`, so the tool environment is identical
except the memory server; the SessionStart hook self-gates on `RFM_AB_ARM`.
Stats join the assignment log with Claude Code's own session transcripts
(user turns, output tokens, edits, duration) and the rfm DB (memory usage
per session), reporting per-arm means with bootstrap CIs and printed
caveats. Aim for ≥20 non-trivial sessions per arm with comparable
`--label`s before drawing conclusions.
