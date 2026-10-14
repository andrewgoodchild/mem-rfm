"""Read-time "recent history" digest: a time-ordered cover of the memory log.

Idea from VictorTaelin/OptMem's cover(): tile the time-ordered log with
ALIGNED power-of-two blocks, recent items verbatim, older ones coarser, under
a fixed budget. Here no LLM does the coarsening: a block of several items is
shown as its date range, its item count, and ONE representative item (the
highest-`score` item in the block, or the first one when no scores are given).

Pure function, stdlib only. EXPLORATORY (bench-quality), not in the product.

Tiling. Item i (0 = oldest) sits in the level-k block j = i >> k, covering
[j*2^k, (j+1)*2^k) clipped to n. Start with every item its own block; while
the rendering exceeds the budget, merge an adjacent pair of sibling blocks
(same level, j even and j+1), oldest relative to its size first. That makes
the old end coarse and leaves the recent end verbatim, and sibling-only merging
keeps every block aligned, so a block's extent depends only on its (k, j),
never on the budget. Which pair merges next: see cover().
"""
import datetime as dt

ITEM_CHARS = 160


def _date(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")


def _clip(text, chars):
    text = " ".join(str(text).split())
    return text if len(text) <= chars else text[:chars].rstrip() + " …"


def _len4(s):
    return max(1, len(s) // 4)


def cover(n, fits):
    """Aligned power-of-two tiling of [0, n) as a list of (k, j) blocks,
    oldest first. `fits(blocks)` -> bool says whether a tiling is within
    budget; merging stops as soon as it is (or nothing is left to merge).

    Each step merges the sibling pair with the largest age-to-size ratio,
    age = number of items newer than the pair, size = the merged block's
    span (ties: the oldest pair). That grades the tiling geometrically,
    ... 8 4 4 2 2 1 1 1 from oldest to newest, instead of collapsing the
    oldest end into one block while the middle stays verbatim."""
    blocks = [(0, i) for i in range(n)]
    while blocks and not fits(blocks):
        best, arg = None, None
        for b in range(len(blocks) - 1):
            (k1, j1), (k2, j2) = blocks[b], blocks[b + 1]
            if k1 == k2 and j1 % 2 == 0 and j2 == j1 + 1:
                hi = min((j2 + 1) << k2, n)
                key = ((n - hi) / (2 << k1), -b)
                if best is None or key > best:
                    best, arg = key, b
        if arg is None:
            break                     # a single block, or nothing mergeable
        k1, j1 = blocks[arg]
        blocks[arg:arg + 2] = [(k1 + 1, j1 >> 1)]
    return blocks


HEADER = ("Recent history (time-ordered, oldest first; older periods "
          "condensed to one representative line):")


def digest(items, budget, ntok=_len4, item_chars=ITEM_CHARS, header=HEADER):
    """Digest text; see plan()."""
    rows = plan(items, budget, ntok, item_chars, header)
    return "\n".join([header] + [r[3] for r in rows]) if rows else ""


def plan(items, budget, ntok=_len4, item_chars=ITEM_CHARS, header=HEADER):
    """items: time-ordered (ts, text) or (ts, text, score) tuples, oldest
    first. Returns the digest's lines as (lo, hi, rep, line) rows, oldest
    first: block [lo, hi) of items, shown via item `rep`. The header plus
    the lines total at most `budget` tokens by `ntok`; [] if nothing fits.

    A single item renders as "- [date] text"; a block of m > 1 items as
    "- [first..last] (m items) text-of-representative"."""
    items = list(items)
    n = len(items)
    if n == 0 or budget <= 0:
        return []
    for a, b in zip(items, items[1:]):
        if b[0] < a[0]:
            raise ValueError("items must be time-ordered, oldest first")
    score = [it[2] if len(it) > 2 and it[2] is not None else None for it in items]
    memo = {}

    def line(blk):
        if blk not in memo:
            k, j = blk
            lo, hi = j << k, min((j + 1) << k, n)
            if hi - lo == 1:
                s = f"- [{_date(items[lo][0])}] {_clip(items[lo][1], item_chars)}"
            else:
                span = range(lo, hi)
                rep = max(span, key=lambda i: (score[i] if score[i] is not None else 0.0, -i))
                d0, d1 = _date(items[lo][0]), _date(items[hi - 1][0])
                when = d0 if d0 == d1 else f"{d0}..{d1}"
                s = f"- [{when}] ({hi - lo} items) {_clip(items[rep][1], item_chars)}"
            memo[blk] = (s, ntok(s) + 1, lo, hi, rep if hi - lo > 1 else lo)
        return memo[blk]

    head = ntok(header) + 1

    def fits(blocks):
        return head + sum(line(b)[1] for b in blocks) <= budget

    blocks = cover(n, fits)
    if not fits(blocks):
        # The tiling bottoms out at the sibling-free blocks of n's binary
        # expansion; drop the oldest of those until it fits.
        while blocks and not fits(blocks):
            blocks = blocks[1:]
    return [(lo, hi, rep, s) for s, _t, lo, hi, rep in map(line, blocks)]
