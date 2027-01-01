# Model Reply Path Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every PARE model call goes through one streaming path, thinking is visible, and no reply is saved as an empty answer.

**Architecture:** agent_core gets `InferenceClient.reply_stream()`, which yields text and reasoning pieces and always ends with one `ModelReply`. PARE's `handle_chat` uses it for every call and handles each way a reply can end. Both clients display a new thinking message.

**Tech Stack:** Python 3.12, httpx, pytest with pytest-asyncio, Textual, prompt-toolkit.

**Spec:** `docs/superpowers/2027-01-01-thinking-handling-design.md`, steps 1 and 2 of "Order of work". The capture-store and replay steps get their own plans.

## Global Constraints

- `InferenceClient.stream()` and `complete()` keep their current behavior. Other callers use them.
- `PARE_MAX_RESPONSE_TOKENS` stays a real limit on every model call.
- Without text, the record saved by `add_assistant_tool_calls` is byte-identical to today's. Compaction matches messages by hash.
- Reasoning is never written to the conversation or `history.jsonl`.
- Everything a client prints from the model goes through `for_display_text` in PARE.
- Do not use or modify the live PARE session, restart the daemon, or install into `PARE/.venv`. The daemon runs from it.
- Docs, comments and commit messages: plain statements, no em dashes.
- PRs are opened for Shane. Merging, tagging and restarting the daemon are his steps.

## Worktrees and test commands

```bash
cd ~/Projects/agent_core && git fetch origin && git worktree add -b feat/model-reply ../agent_core-model-reply-worktree origin/main
cd ~/Projects/PARE && git fetch origin && git worktree add -b feat/model-reply ../pare-model-reply-worktree origin/main
```

`PYTHONPATH` puts the worktrees ahead of the installed packages, so nothing is installed:

```bash
# AC: from agent_core-model-reply-worktree
PYTHONPATH=$PWD ~/Projects/agent_core/.venv/bin/python -m pytest -q
# PARE: from pare-model-reply-worktree
PYTHONPATH=$PWD:$HOME/Projects/agent_core-model-reply-worktree ~/Projects/PARE/.venv/bin/python -m pytest -q
```

Run the full PARE suite as three processes in one command: `tests/test_tui*.py`, the other `tests/test_*.py`, and `docs/audit/qwen`. Check the exit code of each.

## Review Focus

1. A reply of only whitespace. Expected: treated as no answer, not saved as one. (Task 5)
2. A reply cut off while thinking is already off. Expected: no identical retry, straight to the notice. (Task 5)
3. An artifact publish failure between tool rounds. Expected: the later answer does not repeat text shown before the failure. (Task 4)
4. Terminal escapes inside reasoning. Expected: stripped in both clients. (Tasks 4 and 6)
5. The client disconnects while the model is thinking. Expected: no empty answer is saved and the next message works. (Task 5)

---

## Part A: agent_core

### Task 1: `reply_stream()`

**Files:**
- Modify: `agent_core/inference.py`
- Test: `tests/test_reply_stream.py` (create)

**Interfaces:**
- Produces, in `agent_core.inference`:

```python
@dataclass
class TextDelta:
    text: str

@dataclass
class ReasoningDelta:
    text: str

@dataclass
class ModelReply:
    text: str
    reasoning: str
    tool_calls: list[ToolCall]
    finish_reason: str              # as StreamEnd.finish_reason
    partial_tool_call: bool = False
    usage: Usage | None = None

    @property
    def cut_off(self) -> bool: ...  # finish_reason == "length"

async def reply_stream(
    self, messages: list[dict], tools: list[dict] | None = None,
    model: str | None = None,
    reasoning: Literal["on", "off", "auto"] | None = None,
    max_tokens: int | None = None,
) -> AsyncGenerator[TextDelta | ReasoningDelta | ModelReply, None]
```

- [ ] **Step 1: Write the failing tests.** Use `httpx.MockTransport` and an SSE helper in the style of `_sse_response` in `tests/test_inference.py`. `collect(chunks)` returns everything yielded.

| Test | Stream | Assertions |
|---|---|---|
| `test_reasoning_and_text_are_separate` | reasoning `"a"`, `"b"`, content `"x"`, stop | items are `ReasoningDelta("a")`, `ReasoningDelta("b")`, `TextDelta("x")`, then a `ModelReply` with `reasoning == "ab"`, `text == "x"`, `tool_calls == []`, `cut_off is False` |
| `test_text_reasoning_and_usage_kept_with_tool_calls` | reasoning, content `"I'll look."`, tool call split over two chunks, `tool_calls`, usage chunk | last item has the text, the reasoning, one `ToolCall` with parsed arguments, and `usage.total_tokens` |
| `test_cut_off_while_reasoning` | reasoning only, `length` | `cut_off is True`, `text == ""`, `partial_tool_call is False` |
| `test_cut_off_inside_tool_arguments` | arguments `'{"q": "x'`, `length` | does not raise, `tool_calls == []`, `partial_tool_call is True` |
| `test_bad_arguments_without_a_cut_off_raise` | arguments `'{"q":'`, `tool_calls` | raises `json.JSONDecodeError`, as `stream()` does |
| `test_empty_deltas_are_not_yielded` | content `""`, reasoning `""`, content `"x"`, stop | exactly one `TextDelta` and the `ModelReply` |
| `test_request_body_matches_stream` | any | for the same arguments, the JSON body equals the one `stream()` sends, including `max_tokens`, `stream_options` and `chat_template_kwargs` |

- [ ] **Step 2: Run** the AC command on `tests/test_reply_stream.py`. Expected: import error for `ModelReply`.
- [ ] **Step 3: Implement.** Move the payload code in `stream()` into a private helper that both methods use. With `finish_reason == "length"`, never parse tool arguments. Log usage, reasoning length in characters and finish reason at INFO.
- [ ] **Step 4: Run** `tests/test_reply_stream.py tests/test_inference.py`. Expected: all pass, `test_inference.py` unchanged.
- [ ] **Step 5: Commit** `feat(inference): reply_stream returns text, reasoning and tool calls together`

### Task 2: Text on tool-call records

**Files:**
- Modify: `agent_core/conversation.py` (`add_assistant_tool_calls`)
- Test: `tests/test_conversation.py`

**Interfaces:**
- Produces: `Conversation.add_assistant_tool_calls(self, tool_calls: list[dict], text: str | None = None) -> None`

- [ ] **Step 1: Write the failing tests.**
  - `test_tool_calls_record_without_text_is_unchanged`: the message equals `{"role": "assistant", "content": None, "tool_calls": calls}`, and the JSONL line equals `json.dumps` of it.
  - `test_tool_calls_record_keeps_text`: with `text="I'll look."`, `content == "I'll look."`.
  - `test_blank_text_is_saved_as_none`: with `text=" \n"`, `content is None`.
- [ ] **Step 2: Run** them. Expected: the last two fail on the unexpected argument.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `tests/test_conversation.py tests/test_compaction.py`. Expected: pass.
- [ ] **Step 5: Commit** `feat(conversation): keep text sent with tool calls`

### Task 3: Thinking message, CLI display, `/think show|hide`

**Files:**
- Modify: `agent_core/protocol/messages.py`, `agent_core/protocol/__init__.py`, `agent_core/adapters/cli.py`, `agent_core/reasoning.py`, `agent_core/commands/_builtin_impls.py` (`Think`), `pyproject.toml`, `CHANGELOG.md`
- Test: `tests/test_protocol.py`, `tests/test_cli_stream_dedup.py`, `tests/test_reasoning.py`, `tests/test_builtin_commands.py`

**Interfaces:**
- Produces:
  - `ThinkingChunkMessage(token: str = "", type: str = "thinking_chunk")`, exported from `agent_core.protocol`. An empty token means "thinking, text hidden".
  - `agent_core.reasoning.show_reasoning(conversation) -> bool`. True unless `overrides["reasoning_display"] == "hide"`. Also True when `overrides` is missing or not a dict.
  - `_TurnPrinter(renderer, dim: bool = False)`. `run_repl` passes `sys.stdout.isatty()`.

- [ ] **Step 1: Write the failing tests.**
  - Protocol: `ThinkingChunkMessage(token="x")` survives `encode_message` and `decode_message`.
  - `show_reasoning`: default True, `"hide"` False, `"show"` True, object without `overrides` True.
  - `/think hide` sets `overrides["reasoning_display"] = "hide"` and replies `Reasoning display: hide`. `/think show` is the same with `show`. `/think` replies `Reasoning: auto, display: show` by default. `/think hide` does not change `overrides["reasoning"]`. Update the existing assertions for the old replies.
  - `_TurnPrinter` with `dim=False`, exact `(text, end)` values:

| Messages | Expected |
|---|---|
| thinking `"a"`, thinking `"b"`, chunk `"x"` | `("[thinking] a", "")`, `("b", "")`, `("\nx", "")` |
| thinking `""`, chunk `"x"` | `("[thinking] ", "")`, `("\nx", "")` |
| chunk `"hi"`, tool progress | tool text starts with `"\n  ["`, end `"\n"` |
| thinking, tool progress, thinking `"c"` | the last is `("[thinking] c", "")` |
| chunk `"hi"`, thinking `"a"` | the second is `("\n[thinking] a", "")` |
| thinking `"a"`, chunk `"hi"`, response `"hi"` | the last is `("", "\n")`: thinking is not part of the duplicate check |

  - With `dim=True`, thinking `"a"` gives `("\x1b[2m[thinking] a\x1b[0m", "")`. Each chunk carries its own start and reset, so an interrupted turn does not leave the terminal dimmed.

- [ ] **Step 2: Run** the four test files. Expected: the new tests fail.
- [ ] **Step 3: Implement.** `_default_format` returns the token for the new message. `_TurnPrinter` adds the label, newline and dim codes after the renderer has run, because PARE's renderer strips escapes. The existing tests in `test_cli_stream_dedup.py` stay as they are.
- [ ] **Step 4: Set the version** to `1.18.0` and add a changelog entry covering Tasks 1 to 3. State that daemon and clients need restarting together, because older clients reject the new message type.
- [ ] **Step 5: Run** the full agent_core suite. Expected: pass.
- [ ] **Step 6: Commit** `feat(cli): show the model's thinking (1.18.0)`, push, and open the agent_core PR.

---

## Part B: PARE

Tasks 4 to 6 run against the agent_core worktree through `PYTHONPATH`. They do not wait for the release.

### Task 4: Move `handle_chat` to `reply_stream`

**Files:**
- Modify: `pare/agent.py` (`handle_chat`)
- Create: `tests/model_fake.py`
- Test: `tests/test_handle_chat.py`, `tests/test_tool_log.py`, `tests/test_publish_artifact_descriptor.py`, `tests/test_untrusted_content_boundary.py`, `tests/test_unloaded_worker_handback.py`, `tests/test_poll_failure_handback.py`, `tests/test_cli_renderer_sanitizes.py`

**Interfaces:**
- Consumes: `reply_stream`, `TextDelta`, `ReasoningDelta`, `ModelReply` (Task 1), `add_assistant_tool_calls(calls, text)` (Task 2), `ThinkingChunkMessage`, `show_reasoning` (Task 3).
- Produces, in `tests/model_fake.py`:

```python
def reply(text="", *, calls=(), reasoning="", finish=None,
          partial_tool_call=False, usage=None) -> ModelReply
    # finish defaults to "tool_calls" when calls are given, else "stop"

def script(agent, replies, *, repeat_last=False) -> MagicMock
    # Sets agent.inference.reply_stream. Each call yields a ReasoningDelta and
    # a TextDelta when non-empty, then the ModelReply. An Exception in the list
    # is raised. Returns the mock, so call_args_list is available.
```

- [ ] **Step 1: Write `tests/model_fake.py`** and move the existing stubs of `inference.stream` and `inference.complete` in the six chat test files to it. Keep every existing assertion about behavior. An assertion that only checked which of the two methods was called now checks `reply_stream`.
- [ ] **Step 2: Write the failing tests** in `tests/test_handle_chat.py`.
  - `test_every_round_streams` (modes `auto` and `on`): a tool round then an answer. `reply_stream` is called twice, `stream` and `complete` never.
  - `test_text_sent_with_tool_calls_is_saved`: the saved record has both the text and the calls.
  - `test_closing_message_equals_the_stream_across_rounds`: round one `"Looking."` with a call, round two `"Found it."`. The closing text equals all `StreamChunkMessage` tokens joined, and a `TurnRenderer` fed the messages shows `"Found it."` once.
  - `test_reasoning_is_shown_and_not_saved`: a `ThinkingChunkMessage` carries the reasoning, and no saved message contains it.
  - `test_hidden_reasoning_sends_one_empty_chunk_per_call`: with `reasoning_display` set to `hide`, one empty-token message per model call that reasons.
  - `test_usage_recorded_for_every_call`: two calls, two `record_usage` calls.
  - `test_answer_after_publish_failure_does_not_repeat_earlier_text`: text in round one, a publish failure, then an answer. The closing text contains only what streamed after the failure message.
  - In `test_cli_renderer_sanitizes.py`: `ThinkingChunkMessage(token=ATTACK)` renders without unsafe bytes.
- [ ] **Step 3: Run** them. Expected: the new tests fail because `reply_stream` is not called.
- [ ] **Step 4: Implement.** Use one loop: call the model, then either finish or run the tools and go round again. `MAX_TOOL_ROUNDS` still limits tool rounds to 50, and the handback triggers stay as they are. Keep a list of text streamed since the last `ResponseMessage`. The closing `ResponseMessage` is that list joined, including the `Tools run:` line. Update the docstring where it describes streaming.
- [ ] **Step 5: Run** the full PARE suite. Expected: pass.
- [ ] **Step 6: Commit** `feat(chat): one streaming path for every model call`

### Task 5: Cut-off and empty replies

**Files:**
- Modify: `pare/agent.py` (`handle_chat`)
- Test: `tests/test_cut_off_replies.py` (create)

**Interfaces:**
- Consumes: `script`, `reply` (Task 4), `ModelReply.cut_off`, `ModelReply.partial_tool_call` (Task 1).
- Produces, in `pare/agent.py`:

```python
CUT_OFF = "[Reply cut off at the response limit.]"
CUT_OFF_RETRY = "[Reply cut off at the response limit. Retrying with thinking off.]"
EMPTY_RETRY = "[The model returned no answer. Retrying with thinking off.]"
NO_ANSWER = "[No answer from the model. Ask it to continue, or rephrase the question.]"
```

Rules, with blank meaning `text.strip() == ""`:

| Reply | Action |
|---|---|
| Cut off, text not blank, no partial tool call | Stream `CUT_OFF` on its own line. Save the text followed by `CUT_OFF`. End the turn. |
| Cut off, and blank or a partial tool call | Retry |
| Not cut off, blank, no tool calls | Retry |
| Anything else | As in Task 4 |

Retry: stream the retry notice and call again with `reasoning="off"`. Allowed once per turn, and not when the call already had `reasoning="off"`. When it is not allowed, stream and save `NO_ANSWER` and end the turn. Later rounds go back to the channel's mode. Nothing from the failed reply is saved.

- [ ] **Step 1: Write the failing tests.**
  - `test_cut_off_while_thinking_retries_once`: first call and after a tool round (parametrized). The second attempt has `reasoning="off"` and its answer is saved.
  - `test_cut_off_with_text_is_kept`: one model call, saved content ends with `CUT_OFF`.
  - `test_cut_off_inside_a_tool_call_retries`: the partial call is not run and no tool-call record is saved for it.
  - `test_retry_can_call_tools`: the retry returns a tool call, it runs, and the next call uses the channel's mode.
  - `test_second_failure_in_a_turn_ends_it`: saved content is `NO_ANSWER`, and there are two model calls.
  - `test_whitespace_reply_counts_as_empty`: `"\n\n"` triggers `EMPTY_RETRY`.
  - `test_no_retry_when_thinking_is_already_off`: one model call, then `NO_ANSWER`.
  - `test_no_blank_assistant_message_is_ever_saved`: parametrized over the cases above. Every saved assistant message has text or tool calls.
  - `test_disconnect_while_thinking_saves_no_answer`: cancel the task mid-reply. The last saved message is the user's, and a following turn on the same conversation completes.
- [ ] **Step 2: Run** them. Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full PARE suite. Expected: pass.
- [ ] **Step 5: Commit** `fix(chat): retry a cut-off or empty reply once instead of saving a blank`

### Task 6: Thinking in the TUI

**Files:**
- Modify: `pare/tui/widgets/transcript.py`, `pare/tui/app.py`
- Test: `tests/test_tui_transcript.py`, `tests/test_tui_transcript_escapes.py`, `tests/test_tui_app_integration.py`

**Interfaces:**
- Consumes: `ThinkingChunkMessage` (Task 3).
- Produces: `TurnRenderer.thinking: str`, `TurnRenderer.is_thinking: bool`, and `Committed.kind` also allows `"thinking"`.

Behavior:
- A live block above the live reply shows `Thinking...` and the last 2000 characters of reasoning. It is a `Static` with `markup=False`, at most 30% of the chat height, and hidden when the model is not thinking.
- When anything else arrives, the reasoning is committed to the transcript in full as dim plain text. With an empty token there is nothing to commit, and the block only disappears.

- [ ] **Step 1: Write the failing tests.**
  - `TurnRenderer`: thinking `"a"`, `"b"`, chunk `"x"` commits one `Committed("thinking", "ab")` and leaves `live == "x"`. Text before thinking is committed first. An empty token sets `is_thinking` and commits nothing. `flush()` and `end_turn()` commit thinking and clear it. Thinking does not affect the duplicate check on the closing message.
  - App: after a thinking message the block is visible and contains the text. After the answer it is hidden and the transcript has the reasoning once. `[bold]` inside reasoning is shown literally.
  - Escapes: reasoning containing `ESC` and U+202E reaches neither the live block nor the transcript unfiltered.
- [ ] **Step 2: Run** them. Expected: fail, with the message rendered as `[unrendered ThinkingChunkMessage]`.
- [ ] **Step 3: Implement.** Commit through `_write_entry` with `Text(text, style="dim")`. Apply `for_display_text` to the live block where its text is read.
- [ ] **Step 4: Run** the full PARE suite. Expected: pass.
- [ ] **Step 5: Commit** `feat(tui): show the model's thinking`

### Task 7: Live check, docs and PR

**Files:**
- Modify: `docs/tui-quickstart.md`, `pyproject.toml` (agent_core pin)
- Add: the design doc, the October issue note and this plan. They are untracked in the main checkout, so copy them into the worktree.

- [ ] **Step 1: Live check.** Run `handle_chat` from the worktree against the manager, in memory with stubbed tools, using a throwaway script outside the repo. Use the loaded `Qwen3.6-35B-A3B-uncensored-heretic-Q4_K_S`. Check `/status` first and wait if its slot is busy. Do not swap models or print the token.
  - Cap 300, a question that needs long reasoning, as a first call and after a tool round. Expected: thinking arrives live, one retry with thinking off, and no blank assistant message saved.
  - Cap 10000, a short question. Expected: thinking, then one answer, with no notice.
  - In each case, pass the messages through `_TurnPrinter(_PareRenderer(), dim=True)`, as `pare-cli` does. Expected: the thinking text is in the output, the answer is printed once, and the only escape codes are the dim start and reset.
- [ ] **Step 2: Document** the thinking block, `/think show|hide` and the cut-off notices in `docs/tui-quickstart.md`.
- [ ] **Step 3: Commit, push, and open a draft PARE PR** that links the agent_core PR.
- [ ] **Step 4: After Shane tags agent_core `v1.18.0`,** set the pin to `@v1.18.0`, confirm CI passes, and mark the PR ready. Note in the PR that the daemon and clients need restarting together.
