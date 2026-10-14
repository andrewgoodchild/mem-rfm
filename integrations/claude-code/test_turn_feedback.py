#!/usr/bin/env python3
"""turn_feedback.classify: implicit next-prompt feedback. Exit 0 = pass.

The cases pin precision-over-recall: every false positive the first,
looser pattern set produced on real prompts is a synthetic paraphrase
below, and must abstain.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from turn_feedback import classify  # noqa: E402

failures = []


def expect(prompt, label):
    got, cue = classify(prompt)
    ok = got == label
    print(f"  {'ok' if ok else 'FAIL'}  {label:+d} {str(prompt)[:60]!r}"
          + ("" if ok else f" — got {got:+d} ({cue})"))
    if not ok:
        failures.append(prompt)


# Positive: explicit reports, and praise opening the prompt.
for p in ["it works now", "Thanks! now add the tests", "great, commit it",
          "that fixed it", "ok perfect", "LGTM", "works", "This works."]:
    expect(p, +1)

# Negative: the prior turn's work did not do what was wanted.
for p in ["that's wrong", "still failing on CI", "it doesn't work",
          "still getting the same error", "not quite right, the header moved",
          "you broke the build", "the readme is not fixed",
          "please revert that", "nope, that's not it"]:
    expect(p, -1)

# Abstain: questions, ambiguity, cues about the world rather than the turn,
# words that merely contain a cue, and non-human content.
for p in ["does it work?", "is it fixed?", "why is it not working?",
          "thanks, but still failing", "Explain how a covered call works",
          "how much work is that", "move it to the readme as an intro to how it works", "We don't use it at work",
          "now the match is wrong for shared emails",
          "what did not work and what next",
          "add regression tests", "anything here? github.com/x/awesome-lists",
          "Just leave it - let's get a model working",
          "google would have fixed a proxy issue",
          "Yes", "Status", "commit and push",
          "<task-notification>done</task-notification>",
          "[Request interrupted by user]", "/code-review", "",
          "x" * 700, None]:
    expect(p, 0)

print("PASS" if not failures else f"FAIL ({len(failures)})")
sys.exit(1 if failures else 0)
