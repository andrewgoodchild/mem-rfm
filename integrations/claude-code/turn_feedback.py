"""Implicit feedback from the user's next prompt (EXPLORATORY, candidate only).

The idea, ported from MemTensor/memmy-agent's classifyTurnFeedback (MIT):
the prompt a user types after a turn often says how the turn went —
"still failing" / "that's wrong" against, "works now" / "thanks" for. Their
code is not copied; the pattern lists below are our own, written for
coding-agent prompts and checked against real transcripts.

This module only CLASSIFIES. It never touches the ledger: a label here is at
most a candidate outcome logged for audit (user_prompt_submit.py,
RFM_TURN_FEEDBACK=1), because the label is about the PRIOR TURN'S WORK, not
about any memory the turn was shown — "no outcome beats a wrong one".

classify(prompt) -> (label, cue): label is +1, -1 or 0 (abstain), cue the
matched phrase (or why it abstained). Precision over recall:
  * only the prompt's LEAD is read (feedback on the prior turn comes first;
    a cue buried in a long new request is about the new request);
  * long prompts abstain outright (a pasted log or spec is not feedback);
  * pasted/system content (tags, interrupt markers, slash commands) abstains;
  * a lead carrying both polarities abstains ("thanks, but still broken" is
    real but ambiguous to a regex — it is not worth a wrong label).

MEASURED, NOT WIRED (2026-10). On one user's 36 interactive Claude Code
sessions (2,246 follow-up prompts): a memmy-style loose pattern set labelled
15 prompts (0.7%), none of them correctly (0/15 — "how much work", "awesome-
lists" URLs, a "not fixed" complaint read as positive); this tightened set
labels 0. A hand-read random 60 follow-ups held no explicit outcome feedback:
the prompts are consents ("yes"), status polls and new requests. The joint
event the idea needs — a classified prompt after a turn where an rfm memory
was shown AND its condition fired — occurred 0 times: no surviving
interactive transcript carries a real rfm injection, the installed DB's log
shows 0 inferred outcomes and no fired condition in 14 session_ends, and the
live-A/B sessions (19/223 with a memory in play and a condition fired) are
single-prompt `claude -p` runs with no next prompt at all. Kept only as the
tested classifier the evaluation used.
"""
import re

LEAD_CHARS = 160
MAX_CHARS = 600

# Negative cues: the prior turn's work did not do what was wanted. Each
# needs a subject pointing back at that work ("it/that/this"), or is a
# fixed idiom — a bare "wrong"/"regression"/"did not work" is too often
# about the world ("now the match is wrong", "what did not work").
NEG = re.compile(
    r"\b(?:"
    r"(?:that'?s|this is|it'?s|that is|still) (?:still )?(?:wrong|incorrect|broken)"
    r"|not (?:quite )?right"
    r"|(?:it|that|this|still) (?:does ?n[o']?t|did ?n[o']?t|is ?n[o']?t|was ?n[o']?t|not) work(?:ing|ed|s)?"
    r"|(?:is|are|was|were|still) ?n[o']?t (?:been )?fixed"
    r"|still (?:fail\w*|crash\w*|erroring|happening)"
    r"|still (?:getting|seeing|get|see) (?:the )?(?:same )?(?:error|failure|issue|problem)"
    r"|same (?:error|failure|issue|problem)"
    r"|(?:you|that|this|it) broke"
    r"|no luck|that'?s not (?:it|what i)"
    r"|(?:please )?(?:revert|undo) (?:that|this|it|the change)"
    r")", re.I)

# Positive cues: an explicit report that the prior turn's work did what was
# wanted, anywhere in the lead; or praise/thanks OPENING the prompt (the
# shape "thanks — now do X" takes; "awesome-data-quality" mid-prompt or "how
# much work" is not feedback).
POS = re.compile(
    r"\b(?:(?<!how )(?<!what )(?:it|that|this) (?:now )?works\b|works now|working now"
    r"|(?:that|this) (?:fixed|did|solved) it|fixed it\b|did the trick)"
    r"|^\W*(?:ok(?:ay)?\W+)?(?:thanks?\b|thank you|thx\b|perfect\b|excellent\b"
    r"|awesome\b|brilliant\b|lgtm\b|looks good|nice\b|great\b|works\b)",
    re.I)

# Content that is not a human reaction: harness/system wrappers, pasted
# logs, interrupts, slash-command expansions.
NOT_HUMAN = re.compile(
    r"^\s*(?:<[a-z-]+>|\[request interrupted|caveat:|/[a-z]|```|traceback)",
    re.I)


def _asked(text, m):
    """The cue sits in a clause that ends in '?' — a question, not a
    report."""
    end = re.search(r"[.!?\n]", text[m.end():])
    return bool(end) and end.group(0) == "?"


def classify(prompt):
    """(label, cue) for a user prompt as feedback on the turn before it."""
    if not isinstance(prompt, str):
        return 0, "not-text"
    text = prompt.strip()
    if not text:
        return 0, "empty"
    if NOT_HUMAN.search(text):
        return 0, "not-human"
    if len(text) > MAX_CHARS:
        return 0, "too-long"
    lead = text[:LEAD_CHARS]
    neg = NEG.search(lead)
    pos = POS.search(lead)
    # "does it work?" / "why is it not working?" ask, they don't report.
    neg = None if neg and _asked(text, neg) else neg
    pos = None if pos and _asked(text, pos) else pos
    if neg and pos:
        return 0, "mixed"
    if neg:
        return -1, neg.group(0).lower()
    if pos:
        return 1, pos.group(0).lower()
    return 0, "none"
