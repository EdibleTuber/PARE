# Handling model replies: thinking, tool rounds, and the response cap

**Date:** 2027-01-01
**Status:** design approved by Shane 2027-01-01, not implemented.
**Relates to:** `docs/superpowers/2026-10-21-pare-thinking-unhandled.md`
**Code:** agent_core (`inference.py`, `compaction.py`, `conversation.py`, `protocol/messages.py`, `adapters/cli.py`) and PARE (`pare/agent.py` `handle_chat`, `pare/tui/`). The agent loop is in PARE.

## Intent

Every model call in a turn goes through one path and ends in one complete result. `handle_chat` handles each way a reply can end. The operator can see the model thinking, and no reply is saved as an empty answer.

## Evidence

Session `cli-20270101-102441-3844945e`, model `Qwen3.6-35B-A3B`, `PARE_MAX_RESPONSE_TOKENS=10000`. Three blank answers in `history.jsonl`:

| Record | Model call | Path | Finish |
|---|---|---|---|
| 59 | 10:49:42, completion=10000 | `complete()` | not logged |
| 73 | 11:12:59, completion=10000 | `stream()` | length |
| 75 | 11:16:56, completion=10000 | `stream()` | length |

Records were matched to calls by order. The reasoning text was not saved, so reasoning as the cause is inferred from the October replay, which had 2063 characters of reasoning and no content.

The daemon started after agent_core 1.17.0 was installed. The installed `inference.py`, `reasoning.py`, `compaction.py`, `protocol/messages.py` and `adapters/cli.py` match `origin/main`.

## What the code does now

From reading the code. Blank answers were reproduced on both paths (see "Checks done"); the rest was not run:

- The first call in a turn uses `stream()`. Calls after a tool round, and all calls under `/think on`, use `complete()`.
- `stream()` drops `reasoning_content`. `complete()` returns it with text replies and drops it with tool calls. Neither client displays it.
- Text sent alongside tool calls is not saved to history. `complete()` drops it.
- `handle_chat` ignores the finish reason. `complete()` does not return one.
- `stream()` sends no `StreamEnd` after tool calls, so usage for those calls is not recorded.
- A tool call cut off at the cap fails in `json.loads` and ends the turn with a chat error.
- An empty answer is saved and shown with only the `Tools run:` line.

## Design

### 1. One reply path (agent_core)

Add a new `InferenceClient` method that always streams. It yields text pieces and reasoning pieces as separate types, then always one final `ModelReply` with text, reasoning, tool calls, finish reason and usage. `stream()` and `complete()` keep their current behavior for other callers.

If the finish reason is `length`, unfinished tool-call arguments are not parsed and the reply is marked cut off.

### 2. Explicit outcomes (`handle_chat`)

| Reply | Action |
|---|---|
| Text, finished | Save and return |
| Tool calls, finished | Save any text with the calls, run the tools, continue |
| Cut off, with text and no tool call | Save and return the text with a notice that it was cut off |
| Cut off, with no text or a partial tool call | Recover (section 3) |
| Finished with nothing | Same as above |

`Conversation.add_assistant_tool_calls` gets an optional text argument. Without it the saved record is unchanged.

Both clients skip the closing `ResponseMessage` only when it equals everything streamed in the turn. With every round streamed, the closing message has to repeat the whole turn's streamed text, or the answer prints twice.

### 3. Recovery

Tell the operator the reply was cut off, then retry once with thinking off. One retry is allowed per turn, and none if thinking was already off. If that gives no answer either, save and show a short notice in place of an empty answer. The saved notice includes the capture ref of the cut-off reasoning when there is one, so the model can read it if asked to continue.

The cap stays. Compaction subtracts it from the history budget, so changing its size changes that budget too.

### 4. Showing thinking

Add a message type for reasoning text. The CLI prints it dimmed. The TUI shows it in its own live block, then keeps it in the transcript as dim text. Both go through `for_display_text`. `/think show` and `/think hide` get a real effect: hide shows only that the model is thinking.

Clients reject message types they do not know, so the daemon and clients need restarting together.

### 5. Keeping reasoning

Two uses, handled separately.

**Record.** Write each call's reasoning to the capture store with `worker="reasoning"`, including replies that were cut off. It persists per project and can be searched and paged with the existing tools.

`search_capture` returns every worker by default and describes its results as tool results. Reasoning is the model's own guesswork, so default and recent searches exclude `worker="reasoning"`. It is returned when that worker is asked for by name, labelled as earlier reasoning and not evidence.

**Finding it again.** The model gets a cue where earlier reasoning is relevant:

- A default search that also matches reasoning returns the number of matches and how to search for them, without their content: `"reasoning_matches": 3, "hint": "search again with worker='reasoning'"`.
- Reasoning dropped by compaction is replaced with a line naming its ref (section 6).
- A cut-off notice names the ref of the reasoning it cut off (section 3).

The `search_capture` description also documents `worker="reasoning"`.

**Operator view.** `/snapshot` and `/snapshot list` use the same recent lookup, so they keep showing tool results only. Add `/snapshot reasoning` to list stored reasoning. `/snapshot <ref>` already opens any record by ref.

**Replay within a turn.** Send the current turn's reasoning back with its tool calls as `reasoning_content`. The loaded model's template renders it, and the model can read it back.

Reasoning from earlier turns is not sent. It stays in the capture store. PARE has to leave it out itself: the published Qwen3.6 template drops reasoning from earlier turns, but the loaded model's prompt keeps it.

### 6. Compaction

Reasoning stays out of the saved messages:

- `message_hash` covers the whole message, and compaction markers are matched by that hash. Adding or removing a field changes it.
- Evicted messages are written whole to the capture store, which would put reasoning in the default search results.

Keep it in memory for the current turn, keyed by tool-call id, and have `assemble()` attach it to the outgoing copy. `estimate_messages` counts only role, content and tool calls, so it needs to count `reasoning_content` as well.

When a request is over budget, drop replayed reasoning first, oldest first, before stubbing tool output or evicting messages. Each dropped piece is replaced with `[earlier reasoning: read_capture(ref="...")]`, or removed entirely if it has no ref.

## Out of scope

- Replaying reasoning to Gemma. Shane does not plan to keep using it, so the field is sent to Qwen only.
- Turning thinking off by default. `/think off` remains available.
- Removing the cap.
- The mid-turn `ResponseMessage` sent when publishing an artifact fails. Clients treat it as the end of the turn. Separate fix.

## Order of work

1. agent_core: the reply method, the reasoning message type and CLI display, text on tool-call records.
2. PARE: move `handle_chat` to the reply method with explicit outcomes, recovery, and the TUI block.
3. Capture store: write reasoning, exclude it from default searches, and add the match count, the ref in cut-off notices, and `/snapshot reasoning`.
4. Replay within a turn, with the compaction changes.

Steps 1 and 2 fix the blank turns. Step 4 can be compared against step 3 on the same tasks.

## Checks done (2027-01-01)

Against the live manager, model `Qwen3.6-35B-A3B-uncensored-heretic-Q4_K_S`:

| Request | Prompt tokens without reasoning | With reasoning |
|---|---|---|
| Reasoning on a tool call in the current turn | 296 | 811 |
| Reasoning on a tool call in an earlier turn | 308 | 823 |

- An empty `reasoning_content` gave the same count as a missing one (296).
- The model repeated a codeword that appeared only in the replayed reasoning.
- Blank answers were reproduced through `handle_chat` with a 300-token cap, in memory and with stubbed tools. On the first call (`stream()`), finish was `length` and the saved answer was empty. After a tool round (`complete()`), there were 1018 characters of reasoning and the saved answer was empty.

## Tests

- Cut off during reasoning, on the first call and after a tool round.
- Cut off partway through tool-call arguments.
- Cut off with partial text.
- Text and tool calls in one reply: text is saved, and the closing answer prints once in both clients.
- Recovery that also returns nothing.
- Reasoning from an earlier turn is not in the request.
- Over budget with replayed reasoning: reasoning is dropped first and compaction markers still match after a restart.
- Default capture search returns no reasoning content, and returns the match count when reasoning matches.
- `/snapshot` still opens the latest tool result after reasoning is stored, and `/snapshot reasoning` lists reasoning.
- Dropped reasoning and cut-off notices carry a ref that `read_capture` resolves.
