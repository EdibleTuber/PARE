# REUSABLE — read one line PAST the gate; the carve-out sits next to the check


Step 7b-i returned a clean result and was right about it. It traced the model's path to
`hardware_console_send` and stopped at `risk_pool.py:513`
(`if effective in ("high", "critical")`), concluding "the model cannot bypass this
gate".

The very next line is `:514`:
`if effective != "critical" and self.is_session_approved(worker, tool)`. A **high** tool
can be session-approved; a critical one cannot. So one approval covers every later call
— and the design spec's own B6 goes further than synthesis first did:
`record_session_approval` keys on `(worker, tool, generation)` and nothing else, so
"every subsequent `console_send` runs unprompted **with any payload**, not the one the
operator saw", and the model may `console_close` (low) / `console_open` (medium) a
DIFFERENT by-id device and send to that target under the first approval.

RULE: a gate's condition and its exemptions are adjacent in the source. When a review
reports "gated at line N", read N+1 through N+10 before accepting it. The exemption is
almost never in another function — and this one was one line down.
