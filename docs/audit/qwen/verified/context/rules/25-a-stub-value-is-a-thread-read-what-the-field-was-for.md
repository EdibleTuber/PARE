# REUSABLE — a stub value is a thread; read what the field was FOR


The 7c-iii reviewer filed `session_guid="pending"` (hardcoded at
`risk_pool.py:384` and `:720`) as a [Medium] audit defect: trails cannot be grouped
by session. True — and one level short.

The field's docstring (`types.py:376-378`) names its source: "The daemon-session
boundary GUID … (§4.10.1)". §4.10.1
(`specs/2026-05-12-pare-v1-design.md:253-268`) is not an audit feature at all. It
is the prompt-injection boundary: every worker tool result wrapped in
`<untrusted-content id="{guid}">`, with four system-prompt rules. The primitive was
built (`agent_core/boundary.py`), the sibling agent uses it
(`PAL/pal/summarizer.py:12,65,68`), and PARE calls none of it. So `"pending"` was
never a missing audit value — it was **the one visible trace in shipped code that a
specified security control had not been wired in** (filed X8 [Medium]).

The rule: when a field holds a placeholder — `"pending"`, `None`, `0`, `TODO` — do
not file the placeholder. Find what the field was for, usually via its own docstring
or the spec section it cites, and ask whether the thing that would have populated it
exists. The placeholder is the symptom; the absent producer is the finding.

Corollary worth keeping: a declared-and-never-written field is a cheap grep
(`recipe_id` and `parent_call_id` in `AuditEntry` are two more, both
benign-reserved) and a good entry point into unbuilt design.
