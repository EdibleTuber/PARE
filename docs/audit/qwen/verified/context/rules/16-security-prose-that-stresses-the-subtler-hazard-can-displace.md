# REUSABLE — security prose that stresses the subtler hazard can displace the obvious one


This is the mechanism behind X7 and it is the most transferable thing step 7a produced.

Two documents explain the artifact retrieval hazard carefully and at length:

- `agent_core/workers/artifacts.py:176-187` — "Building an argv list and calling
  shlex.quote are NOT sufficient on their own -- they protect the operator's LOCAL
  shell only", then prescribes an SFTP-mode transfer, because under legacy `scp -O`
  the REMOTE shell re-parses the path.
- `docs/superpowers/specs/2026-09-12-artifact-wiring-design.md:221-226` — the same
  argument, same conclusion.

Both are CORRECT. The implementation then adopted the prescribed remedy — default-mode
`scp`, no `-O`, so the remote half genuinely is handled — and applied no quoting at
all. "Quoting protects the local shell only" states that quoting is INSUFFICIENT.
Neither document ever says it is still NECESSARY. The emphasis on the subtler hazard
displaced the obvious one, and the result is local command injection in the shipped
line.

RULE: when documentation argues that a well-known mitigation is insufficient, check
whether the code dropped it entirely. The more carefully a document explains why the
obvious defence is not enough, the likelier an implementer reads it as "not needed".
Look for the pattern wherever a security comment says "X is not sufficient" without
also saying "do X anyway" — and when writing such a comment, say both.
