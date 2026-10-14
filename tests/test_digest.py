#!/usr/bin/env python3
"""Tests for bench-quality/digest.py (the read-time recent-history digest).

Run: python3 tests/test_digest.py  (stdlib only)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bench-quality"))
import digest as D  # noqa: E402

FAILED = []
DAY = 86400.0


def check(name, cond, detail=""):
    if not cond:
        FAILED.append(name)
        print(f"  FAIL  {name}" + (f" — {detail}" if detail else ""))


def items(n, score=None):
    return [(i * DAY, f"item number {i}") + ((score(i),) if score else ()) for i in range(n)]


def test_edges():
    check("empty log", D.digest([], 100) == "")
    check("zero budget", D.digest(items(5), 0) == "")
    check("budget below header", D.digest(items(5), 3) == "")
    try:
        D.digest([(2 * DAY, "b"), (DAY, "a")], 100)
        check("unordered raises", False)
    except ValueError:
        pass


def test_all_fit_verbatim():
    rows = D.plan(items(6), 10_000)
    check("all verbatim", [(lo, hi) for lo, hi, _r, _l in rows] == [(i, i + 1) for i in range(6)])
    txt = D.digest(items(6), 10_000)
    check("header first", txt.splitlines()[0] == D.HEADER)
    check("verbatim line", "- [1970-01-01] item number 0" in txt, txt)


def test_budget_and_alignment():
    for n in (1, 2, 3, 7, 16, 33, 100, 257):
        for budget in (25, 40, 60, 100, 200, 400, 1000, 5000):
            rows = D.plan(items(n), budget)
            txt = D.digest(items(n), budget)
            used = D._len4(D.HEADER) + 1 + sum(D._len4(r[3]) + 1 for r in rows)
            check(f"budget n={n} b={budget}", not rows or used <= budget, f"{used}")
            check(f"text matches plan n={n} b={budget}",
                  txt == ("\n".join([D.HEADER] + [r[3] for r in rows]) if rows else ""))
            spans = [(lo, hi) for lo, hi, _r, _l in rows]
            for lo, hi in spans:
                size = hi - lo
                full = 1 << (size - 1).bit_length()
                check(f"aligned n={n} b={budget} [{lo},{hi})",
                      lo % full == 0 and (size == full or hi == n))
            check(f"contiguous n={n} b={budget}",
                  all(a[1] == b[0] for a, b in zip(spans, spans[1:])))
            check(f"ends at newest n={n} b={budget}", not spans or spans[-1][1] == n)
            if spans and spans[0][0] == 0:
                sizes = [hi - lo for lo, hi in spans]
                # Graded: block size never grows toward the recent end
                # (the final block may be a clipped partial one).
                check(f"graded n={n} b={budget}",
                      all(a >= b for a, b in zip(sizes, sizes[1:-1])), str(sizes))


def test_recent_verbatim_old_coarse():
    rows = D.plan(items(64), 200)
    check("newest verbatim", rows[-1][:2] == (63, 64))
    check("oldest coarsened", rows[0][1] - rows[0][0] > 1)
    check("coarse line shows range and count",
          "1970-01-01.." in rows[0][3] and "items)" in rows[0][3], rows[0][3])


def test_representative():
    # Without scores a block shows its first item; with scores, its best.
    rows = D.plan(items(16), 60)
    check("no score -> first", all(r[2] == r[0] for r in rows), str(rows))
    rows = D.plan(items(16, score=lambda i: 1.0 if i == 5 else 0.1), 60)
    blk = [r for r in rows if r[0] <= 5 < r[1]][0]
    check("score -> argmax", blk[2] == 5 and "item number 5" in blk[3], str(blk))


def test_clip():
    long = [(0.0, "x" * 1000)]
    line = D.plan(long, 10_000)[0][3]
    check("item clipped", len(line) < D.ITEM_CHARS + 30 and line.endswith("…"), line)


if __name__ == "__main__":
    for fn in (test_edges, test_all_fit_verbatim, test_budget_and_alignment,
               test_recent_verbatim_old_coarse, test_representative, test_clip):
        fn()
    if FAILED:
        print(f"\n{len(FAILED)} FAILURE(S)")
        sys.exit(1)
    print("all digest tests passed")
