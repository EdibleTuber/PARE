# REUSABLE — a claim quantified over a SET is settled by a census, not by one member of it


"Tests pass a tmp path" (`pare/tui/app.py:353-354`) is a claim about every
test that constructs the app. Synthesis settled it by grepping, finding
`tests/test_tui_operator_fixes.py:74`'s
`kwargs.setdefault("tui_config_path", tmp_path / ...)`, and marking the lead
CONSISTENT. The claim is false: `tests/test_tui_app_integration.py` constructs
`PareTUI(` eight times and never passes it. The G2+G6 dispatch caught it.

**This is rule 42 recurring in a new costume** — settle the hard or convenient
part, then credit the quantifier — and it recurred one audit session after rule
42 was written, which is the useful fact. Rule 42 said "re-read the claim and
enumerate every assertion". That is not enough on its own, because here there
was only ONE assertion; what went unenumerated was the SET the assertion ranges
over.

**The operational form: when a claim says tests, callers, panes, workers, every
or all, produce the list and count it before judging.** The cost is one command
in this codebase:

    for f in $(grep -rln "PareTUI(" tests/); do \
      echo "$f: $(grep -c 'PareTUI(' $f) ctor / $(grep -c tui_config_path $f) cfg"; done

Two columns per file, and the outlier is visible immediately. A single `grep -rn`
that returns a hit answers "does any member do this", which is a different
question and usually the wrong one.

**And when a census finds a split, check whether the suite states a policy
somewhere**, because that converts a doc defect into a code defect: here
`test_tui_operator_fixes.py:9` says "nothing touches the real `~/.config`", so
the docstring is right and the other test file is the party out of line. That
decides which side the fix belongs on, and most W-class findings get fixed in
the prose — this one must not be.
