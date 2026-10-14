#!/usr/bin/env python3
"""memory_update supersedes instead of overwriting: the old text is kept as
a version (rfm_memory_versions: superseded_by, valid_from, invalid_at), the
live row keeps its id and ledger, default search sees only current text,
and memory_search(as_of=...) answers what was valid then. Also: the schema
migration is idempotent and upgrades a pre-versioning store in place;
delete forgets every version; rows pruned behind the server's back don't
leave orphan history. No model download: embed() is stubbed. Exit 0 = pass.

Usage: .venv/bin/python test_supersede.py
"""
import os
import sqlite3
import struct
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="rfm-supersede-")
os.environ["RFM_MEMORY_DB"] = os.path.join(TMP, "s.db")
os.environ["RFM_LOG"] = "0"
sys.path.insert(0, HERE)
import server  # noqa: E402  (needs the integration venv)

failures = []


def check(name, ok, detail=""):
    print(f"  {'ok' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail
                                                   else ""))
    if not ok:
        failures.append(name)


# Axis-aligned toy embedding: texts mentioning the same topic word embed
# identically, so ranking is deterministic and no model loads.
AXES = ["build", "deploy", "python", "other"]


def fake_embed(text):
    v = [1.0 if w in text.lower() else 0.0 for w in AXES[:-1]]
    v.append(0.0 if any(v) else 1.0)
    n = sum(x * x for x in v) ** 0.5
    return struct.pack("4f", *[x / n for x in v])


server.embed = fake_embed


def reopen(path):
    if server._db is not None:
        server._db.close()
    server._db = None
    server.DB_PATH = path


print("pre-versioning store migrates in place, idempotently")
legacy = os.path.join(TMP, "legacy.db")
c = sqlite3.connect(legacy)
server.rfm.register(c)
c.execute("SELECT rfm_init()")
c.execute("ALTER TABLE rfm_memories ADD COLUMN embedding BLOB")
c.execute("ALTER TABLE rfm_memories ADD COLUMN scope TEXT")
c.execute("INSERT INTO rfm_memories(id, content, created_at, embedding) "
          "VALUES (1, 'build with make all', ?, ?)",
          (time.time() - 86400 * 30, fake_embed("build")))
c.commit()
c.close()
reopen(legacy)
d = server.db()
cols = {r[1] for r in d.execute("PRAGMA table_info(rfm_memories)")}
check("valid_from column added", "valid_from" in cols, str(cols))
check("versions table created", d.execute(
    "SELECT count(*) FROM sqlite_master WHERE name = 'rfm_memory_versions'"
).fetchone()[0] == 1)
server._ensure_versions(d)          # second run: no error, nothing changes
reopen(legacy)
server.db()
check("re-open is a no-op", server._get(1).content == "build with make all")

print("update supersedes, keeping id and ledger")
d = server.db()
d.execute("SELECT rfm_record_access(1)")
d.execute("SELECT rfm_record_outcome(1, 1.0)")
d.commit()
before = server._get(1)
t_before = time.time()
time.sleep(0.01)
u = server._update(1, "build with ninja, make all is gone")
after = server._get(1)
check("status updated", u.status == "updated", u.status)
check("same id, new content", after.id == 1
      and after.content.startswith("build with ninja"), after.content)
check("ledger carried by the live id",
      (after.accesses, after.outcomes, after.value)
      == (before.accesses, before.outcomes, before.value),
      f"{before} -> {after}")
check("one version kept", after.versions == 1, str(after.versions))
v = d.execute("SELECT superseded_by, content, valid_from, invalid_at "
              "FROM rfm_memory_versions").fetchall()
check("version row points at the slot, with a closed window",
      len(v) == 1 and v[0][0] == 1 and v[0][1] == "build with make all"
      and v[0][2] < v[0][3], str(v))

print("idempotent re-send mints no version")
again = server._update(1, "build with ninja, make all is gone")
check("status unchanged", again.status == "unchanged", again.status)
check("still one version", server._get(1).versions == 1)

print("default search sees only the current text")
hits = server._search("build")
check("only the new text", [h.content for h in hits]
      == ["build with ninja, make all is gone"], str(hits))
check("no valid_until on current hits", all(h.valid_until is None for h in hits))
live = [r[0] for r in d.execute("SELECT content FROM rfm_memories")]
check("hooks/sweep (direct rfm_memories readers) never see old text",
      "build with make all" not in live, str(live))

print("as_of search answers what was valid then")
past = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t_before - 1))
old_hits = server._search("build", as_of=past)
check("as_of before the update returns the old version",
      [h.content for h in old_hits] == ["build with make all"], str(old_hits))
check("old hit is marked valid_until and keeps the slot id",
      old_hits and old_hits[0].valid_until is not None and old_hits[0].id == 1,
      str(old_hits))
today = time.strftime("%Y-%m-%d")
now_hits = server._search("build", as_of=today)
check("as_of today (end of day) returns the current version",
      [h.content for h in now_hits] == ["build with ninja, make all is gone"],
      str(now_hits))
acc = server._get(1).accesses
server._search("build", as_of=past)
check("as_of search records no access", server._get(1).accesses == acc)
ancient = server._search("build", as_of="2000-01-01")
check("as_of before creation returns nothing", ancient == [], str(ancient))
try:
    server._search("build", as_of="last tuesday")
    check("bad as_of rejected", False)
except ValueError:
    check("bad as_of rejected", True)

print("scope applies to versions too")
sid = server._save("deploy via the blue pipeline", scope="proj-a").id
server._update(sid, "deploy via the green pipeline")
far = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + 3600))
check("other scope cannot see the version",
      server._search("deploy", scope="proj-b", as_of=far, min_score=0.5) == [])
check("own scope can", [h.content for h in server._search(
    "deploy", scope="proj-a", as_of=far, min_score=0.5)] == ["deploy via the green pipeline"])

print("delete forgets every version; pruned rows leave no orphans")
server._delete(sid)
check("versions deleted with the memory", d.execute(
    "SELECT count(*) FROM rfm_memory_versions WHERE superseded_by = ?",
    (sid,)).fetchone()[0] == 0)
pid = server._save("python 3.9 is the floor").id
server._update(pid, "python 3.11 is the floor")
d.execute("DELETE FROM rfm_memories WHERE id = ?", (pid,))   # prune/evict path
d.commit()
check("orphan version invisible to as_of search",
      server._search("python", as_of=far, min_score=0.5) == [])
reopen(legacy)
d = server.db()
check("orphans dropped at next open", d.execute(
    "SELECT count(*) FROM rfm_memory_versions WHERE superseded_by = ?",
    (pid,)).fetchone()[0] == 0)

print()
if failures:
    print(f"FAILED: {len(failures)} — {', '.join(failures)}")
    sys.exit(1)
print("all passed")
