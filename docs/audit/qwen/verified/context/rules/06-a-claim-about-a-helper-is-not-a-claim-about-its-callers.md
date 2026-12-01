# REUSABLE — a claim about a helper is not a claim about its callers


Dispatch 46's reviewer ruled out the None-rendering path because "worker `_ok()`
always includes these keys in success responses". It does not. `_ok` is
`def _ok(summary: str, **extra: Any)` returning `json.dumps({"summary": summary, **extra})`
(`pare-frida-mcp/src/pare_frida_mcp/tools.py:26-29`) — it guarantees `summary` and
nothing else. Whatever else appears is passed by the caller.

The conclusion survived, because synthesis checked all three call sites and they do
pass the keys (`tools.py:63`; `:117-118` AND `:124-125`; `:133`). The point is that
`attach` has TWO success paths — live-session reuse and fresh attach — and the
reviewer's reasoning would not have distinguished them. A reachability argument has to
be made at the call sites, never from the signature of the thing being called.
