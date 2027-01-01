# PARE does not handle model "thinking" — known issue (pinned)

**Status:** documented, deferred by decision (Shane, 2026-10-21). Do not fix yet.
**Severity:** UX/design flaw + a reproducible blank-turn bug.
**Surfaced:** live run on `Qwen3.8-27B-UD-Q6_K`, session
`~/vault/_channels/pare/cli-20261020-203249/history.jsonl`.

## The complaint (operator's framing)

PARE has **no handling and no indication** of the model thinking. When the
model spends a turn reasoning, the operator gets no signal that anything is
happening. In the observed session the client appeared to "time out and go
back to the prompt" (a blank turn), and on re-prompt (`You ok PARE?`) the
reasoning came through `pare-cli` with no framing around it.

Two distinct defects live under this one heading:

1. **No "thinking" indicator.** If the model is reasoning, the UI shows
   nothing — not a spinner, not a status line, not a collapsed block. That is
   a visual-design flaw on its own.
2. **A blank assistant turn.** A reasoning-only segment can produce an empty
   on-screen reply (see repro below).

The desired end state is that PARE **handles** thinking deliberately — signals
it, and ideally can surface the reasoning on purpose — not that it merely
suppresses it.

## What testing established (2026-10-21, against the live P40 manager)

Model gating, same prompt, non-streaming, `enable_thinking` via
`chat_template_kwargs`:

| model | default (no flag) | `enable_thinking=False` | `=True` |
|---|---|---|---|
| Qwen3.8-27B | thinks → `reasoning_content`; content varies | **suppressed**, clean content + tool calls | thinks → `reasoning_content` |
| gemma-4-26b | thinks → `reasoning_content` (content empty, `finish=length`) | **suppressed**, clean content | thinks, content empty, `length` |

Findings:

- **Both families behave identically on this llama.cpp build:** thinking
  defaults **ON**, lands in `reasoning_content` (never `<think>` in `content`
  in any probe), and `enable_thinking=False` cleanly turns it off.
- **The divergence is in agent_core, not the models.**
  `agent_core/reasoning.py::shape_request` sends `enable_thinking=False` only
  for the `gemma` arm; the `qwen3` arm is `pass`. And `_identify_family` does
  `model.startswith("qwen3")` **case-sensitively**, so the real ids
  (`Qwen3.8…`, `Qwen3.5…`, `Qwen3.6…`, capital `Q`) don't match the qwen arm at
  all — they fall through to `case None: pass`. Net: **qwen is never told to
  stop thinking** in PARE; gemma is.
- **Blank-turn repro (exact):** replaying the session's turns 1–18 verbatim
  (default config, thinking on, tools, streaming) →
  `reasoning_content`=2063 chars, `content`=0, no tool call within budget.
  agent_core's streaming path drops `reasoning_content`, so the operator sees
  an empty reply. This is turn 17.

## Open question — do NOT assume it's resolved

The operator **confirmed the reasoning text arrived through `pare-cli`**, not
from logs. My static read of the installed agent_core (1.12.1, in
`.venv/.../site-packages`) disagrees: `InferenceClient.stream()` reads only
`delta.content` and `delta.tool_calls` and never yields `reasoning_content`;
neither the CLI `_default_format` nor the TUI `TurnRenderer` prints
`ResponseMessage.reasoning`; history never persists it. So by the code I read,
the reasoning *cannot* reach the terminal — yet it did.

That contradiction is unresolved. Before fixing, **verify what the running
daemon actually executes** (it may differ from the installed tree, or there is
a yield path I did not find). Trust the observation; treat my code-trace as
possibly stale. Reproduce the on-screen reasoning first, then fix.

## Fix lever (identified, deferred)

Minimal mechanical fix for the blank turn: in `agent_core/reasoning.py`, give
qwen the gemma treatment (`enable_thinking=False` when mode is off) and make
`_identify_family` case-insensitive / cover `qwen3.x`. Verified by experiment
that `enable_thinking=False` yields clean qwen content + tool calls.

But suppression is **not** what the operator wants as the final answer — they
value seeing the model's reasoning for RE work. The real work is to *handle*
thinking: a thinking indicator in the CLI/TUI, and a deliberate path to
capture/surface `reasoning_content` (wire up `/think show`, which is currently
a no-op for the stream path). Scope that when we pick this up.

## Related

- `agent_core/reasoning.py`, `agent_core/inference.py` (`stream`, `complete`)
- `agent_core/adapters/cli.py` (`_default_format`, `_TurnPrinter`)
- `pare/tui/widgets/transcript.py` (`TurnRenderer`), `pare/cli.py` (`_PareRenderer`)
- The `/think` command: `agent_core/commands/_builtin_impls.py::Think`
  (on/off set `overrides["reasoning"]`; show/hide are declared CLI-only and
  currently do nothing).
