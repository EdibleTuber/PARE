# Hand control back when the model needs an unloaded worker

**Date:** 2027-01-02
**Status:** built on `feat/request-worker`. Live check not done.
**Related:** `docs/superpowers/2027-01-01-thinking-handling-design.md`,
`docs/superpowers/2026-09-05-dynamic-workers-build-record.md`
**Code:** PARE only (`pare/agent.py`, `pare/prompts/system.md`). No agent_core change.

## What happened

In session `cli-20270102-084825-3dacc651` I asked PARE to map a flash dump. The
daemon had loaded `apk` and `mitm`. `firmware` is declared in `workers.yaml` with
`autoload: false` and was not loaded.

The model tried `read_file` on the binary several times, searched the vault, then
went into a thinking loop about using the firmware worker. It did not ask for the
worker. The loop was inside one model reply: the call started at 08:54:42 and the
log has no finished reply for it.

With `firmware` loaded, the same request in the next session called
`firmware_load` on the first reply.

## Cause

- Only loaded workers' tools are in the model's schema, so it had no call to make
  for the firmware worker.
- `system.md` says the operator loads `hardware`, but does not mention `firmware`.
  Its "say what you need and why, then stop" rule is written for tools that
  disappear mid-session.
- The existing unloaded-worker handback (Trigger 3 in `handle_chat`) needs the
  model to call an unloaded worker's tool twice. It made no such call.

## Goals

- The model can ask for an unloaded worker, and asking ends the turn.
- The operator sees which worker, why, and the command to load it.
- The operator still decides what gets loaded.

## Non-goals

- Loading the worker automatically.
- Detecting repeated thinking. Considered and dropped as over-engineering.

## Design

### 1. `request_worker(name, why)`

One tool, rather than a stub for each unloaded tool. Stubs cost context, and PARE
does not know an unloaded worker's tools until it connects.

- Build the schema at the start of each turn from `worker_manager.status()`.
  `name` is an enum of the workers that are declared and not loaded. The
  description lists each one with its `capability_tags`.
- Leave the tool out when every declared worker is loaded, or when there is no
  worker manager.
- `handle_chat` handles the call before dispatch. It does not reach the executor.
- Use the existing `_settle_and_handback`, so every tool call id in the round
  gets a result.
- If `name` is missing, unknown or already loaded, return a tool result saying so
  and continue the turn.

### 2. Handback message

```
I need the `firmware` worker, and it is not loaded.

Why: to map the flash dump and search it for telnet and port 30009.

Run `/worker load firmware`, then tell me to continue.
```

The message is saved to the conversation. Reasoning is not kept between turns, so
the worker and the reason have to be in the message for "continue" to work.

### 3. Prompt

In `system.md`, extend "Your toolset can change mid-session" to cover workers that
were never loaded: when a task needs one, call `request_worker` and do not work
around it with other tools. Point the hardware section at the same tool.

Trigger 3 stays as it is, for calls made from stale history.

## Tests (fake model)

- `request_worker("firmware", ...)` ends the turn. The message has the worker, the
  reason and `/worker load firmware`, and nothing is dispatched.
- Other tool calls in the same round all get results.
- An unknown or already loaded name returns a tool result and the turn continues.
- The schema lists only unloaded workers, and is absent when all are loaded.
- After `/worker load firmware`, the next turn's schema no longer offers it.
- Calls to loaded workers still dispatch.

Live check: repeat the flash dump request with `firmware` unloaded and confirm the
model asks for it. The fake-model tests do not show whether the model will use the
tool.
