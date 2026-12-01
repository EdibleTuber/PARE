# REUSABLE — when a finding's own supporting text restates the thing it denies, that is the tell


The G4 dispatch filed "[Low] SIGHUP handler docstring rationale is inverted"
against `pare/tui/app.py:526`, arguing that "it is in its own session, so it
gets no hangup" explains why the daemon is SAFE rather than why the handler is
needed. Its own next sentence was: "The daemon's session isolation means it
won't receive SIGHUP, but the TUI's death without cleanup would orphan it."

That is precisely what the docstring says. Read whole, it is: SIGHUP's default
"kills the process without running on_unmount -- **orphaning a daemon we
spawned** (it is in its own session, so it gets no hangup)" — the parenthetical
exists to explain why the daemon is ORPHANED instead of dying alongside us,
which is the entire justification for installing the handler.

**So when adjudicating a "the stated reason is wrong" finding, read the
finding's own explanation as a candidate paraphrase of the docstring before
reading it as a refutation of it.** If the two say the same thing, the finding
is self-refuting and the reviewer has mistaken a fragment for the whole
sentence. This is the specific failure mode of quoting a parenthetical without
its main clause — and it is the mirror of rule 42, where synthesis settled the
hard half of a claim and credited the rest: here a reviewer settled the whole
claim and then disbelieved it.

**Generalisation worth holding:** a reviewer that is reasoning soundly and
labelling badly is far more common than one reasoning unsoundly. Check the
reasoning before the label, and keep the reasoning when the label is wrong —
the G5 dispatch's best contribution (the generation check guards the indicator,
not the content) arrived attached to six findings that were not findings.
