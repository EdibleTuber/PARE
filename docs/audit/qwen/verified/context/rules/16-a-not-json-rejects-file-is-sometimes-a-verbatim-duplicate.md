# REUSABLE — a `not_json` rejects file is sometimes a verbatim duplicate


Two measured this session. `p5_claims__pare_commands_frida_actions.rejects.jsonl`: 27
lines → exactly the 3 accepted leads. `p6a_code.rejects.jsonl`: 1650 lines → exactly
185 objects that are an EXACT SET-MATCH for the 185 accepted rows (compared on
key/file/line/role/value; 0 only-in-rejects, 0 only-in-accepted).

So a large `not_json` rejects file is not by itself evidence of lost content — in these
cases the model emitted pretty-printed JSON, the harness rejected it line by line, and
then it re-emitted the same rows compactly. The recovery backlog is therefore narrower
in some files than a raw reject count suggests, and the only way to know which is to
reassemble and set-compare per file.

`quote_mismatch` is NOT like this. Those rows are complete lead objects that failed only
the single-line citation gate; they are never duplicates of accepted rows, and the
222-lead measurement over p1–p5 stands.


## Dispatch 52 — the p6 analytical pass (config surface)
