"""PareAgent — minimal Agent subclass.

Extension points:
    name (ClassVar)                — short slug, e.g. "pare"
    env_prefix (ClassVar)          — env-var prefix, derived from name if None
    tools (ClassVar list[type])    — Tool subclasses to register
    commands (ClassVar list[type]) — Command subclasses to register
    disabled_builtins              — names from BUILTIN_TOOLS / BUILTIN_COMMANDS to skip
    setup() override               — construct domain-specific resources
    system_prompt(ctx) override    — build the per-turn system prompt
"""
from __future__ import annotations

import asyncio
import base64
from contextlib import suppress
import json
import logging
import os
import shlex
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import AsyncIterator

from agent_core.protocol import (
    ChatMessage,
    CommandMessage,
    ErrorMessage,
    ResponseMessage,
    StreamChunkMessage,
    ThinkingChunkMessage,
    ToolProgressMessage,
)

from agent_core.agent import Agent, HandlerContext
from agent_core.inference import ReasoningDelta, TextDelta
from agent_core.reasoning import can_turn_thinking_off, show_reasoning
from agent_core.workers import MCPClientPool, WorkerManager
from agent_core.workers.registry import WorkerRegistry
from agent_core.workers.risk import RiskGate
from agent_core.workers.risk_pool import RiskAwareToolPool
from agent_core.workers.audit import AuditLog

from pare.commands.exit import Exit
from pare.commands.hello import Hello
from pare.commands.health import Health
from pare.commands.snapshot import Snapshot
from pare.commands.frida_views import Devices, Ps, Apps, Sessions
from pare.commands.frida_actions import Select, Attach, Detach
from pare.commands.mitm import Mitm
from pare.commands.worker import Worker
from agent_core.capture import CaptureLayer, CaptureRecord, CaptureStore, SearchCapture, ReadCapture
from pare.capture_store import CaptureStoreManager
# Importing this is what registers PaneActivityMessage with agent_core's
# decode_message/encode_message registry (pare/protocol.py's @register_message
# only runs when the module is imported — see agent_core/protocol/transport.py
# register_message()/decode_message()). pare/agent.py is imported by every
# entry point (pare/__main__.py) and virtually every test, and handle_other
# below needs the class itself for its isinstance() check, so this import
# cannot be dropped by a refactor without also breaking handle_other outright
# -- unlike a bare `import pare.protocol` for its side effect alone, which a
# later cleanup pass could mistake for dead code and delete.
from pare.protocol import PaneActivityMessage
from pare.project_slug import ProjectSlugError, resolve_project_slug
from pare.handback import (
    COMMIT_TOOLS, NAME_SEARCH_TOOLS, POLL_TOOLS,
    POLL_FAILURE_LIMIT, is_worker_failure, poll_failure_question,
    candidate_classes, near_duplicate, normalize_class,
    disambig_question, spin_question,
    REQUEST_WORKER, request_worker_problem, request_worker_question,
    request_worker_schema,
)
from agent_core.boundary import generate_guid, wrap_untrusted
from pare.repeat_guard import RepeatGuard
from pare.tool_log import ToolLog
from pare.arcticbase import ArcticBaseClient, ArcticBaseError
from pare.heartbeat import (BEAT_INTERVAL_SECONDS, Heartbeat)
from pare.tools import PublishFinding, ReadFile, ReadVaultDoc, StaticAnalyze
from pare.tools._http import ApkReAgentsClient

logger = logging.getLogger(__name__)


async def _teardown_step(
    label: str, aw, cancelled: BaseException | None, *, we_cancelled_it: bool = False
) -> asyncio.CancelledError | None:
    """Run one shutdown teardown step so that it cannot skip the next one.

    EVERY failure is contained here, because the whole point of the
    teardown sequence is that each step happens. A step that raises used to
    propagate and skip all the steps after it -- MEASURED: with
    `stop_liveness` raising, `close_all` was never called -- which is the
    same harm the guard around the drain was added to prevent, one step
    further along. Shutdown is also the last chance to stop a worker
    subprocess, so there is nothing later that would retry.

    `cancelled` is the CancelledError `ashutdown` has already absorbed, if
    any, and it changes two things:

      * The await is SHIELDED. The task is still the target of a
        cancellation, so a second delivery would otherwise abandon this
        step's own work half-done. `asyncio.ensure_future` is what gives
        `shield` the future it requires: for a coroutine that means a new
        Task is created here and it is that Task the shield protects, and
        for an argument that is already a Task (the pane-activity task) it
        is returned unchanged. On the `cancelled is None` path this is a
        plain await -- no extra task, no change in timing or exception
        behaviour on the path every normal shutdown takes.

      * A CancelledError from the await is ABSORBED rather than re-raised,
        so a second cancel cannot skip the remaining steps either.

    RETURNS a CancelledError this step absorbed, or None. **The caller MUST
    re-raise it**, and that requirement is not decoration: `ashutdown`'s
    docstring contracts that a CancelledError out of
    `worker_manager.close_all()` reaches the caller, because close_all
    suppresses plain Exception internally and cancellation is the one thing
    it must not swallow -- and a pre-existing test pins exactly that. An
    earlier version of this helper discarded the cancel instead and broke
    that test, which is how the contract was found. Absorbing a cancel to
    finish the teardown is right; losing it is not.

    `we_cancelled_it` IS THE WHOLE DISTINCTION, and getting it wrong in
    either direction is a bug. Awaiting a task WE just cancelled raises
    CancelledError as its expected, successful outcome -- it says the task
    stopped, which is what we asked for, and it says nothing about whether
    `ashutdown` is itself being cancelled. Reporting it as an absorbed
    cancel made a clean shutdown raise CancelledError at its caller. It is
    the same distinction finding A4 drew at `_detect_or_spawn_daemon`: a
    cancel we caused is not a cancel of us.
    """
    try:
        if cancelled is None:
            await aw
        else:
            await asyncio.shield(asyncio.ensure_future(aw))
    except asyncio.CancelledError as exc:
        if we_cancelled_it:
            logger.debug("shutdown step %s stopped as asked", label)
            return None
        logger.warning(
            "shutdown step %s was cancelled; the remaining steps still run "
            "and the cancel is re-raised once they have", label,
        )
        return exc
    except Exception:
        logger.exception("shutdown step %s failed; continuing teardown", label)
    return None

# Per-turn project store, set by _bind_store() at the top of each handler and read
# by the CaptureLayer's provider and by the retrieval tools (ctx.agent.capture_store).
# A ContextVar (not an instance attr) so concurrent channels on the one daemon never
# see each other's store.
_current_store: ContextVar[CaptureStore | None] = ContextVar("pare_capture_store", default=None)


# What the operator sees when a model reply ends without a usable answer.
CUT_OFF = "[Reply cut off at the response limit.]"
CUT_OFF_RETRY = "[Reply cut off at the response limit. Retrying with thinking off.]"
EMPTY_RETRY = "[The model returned no answer. Retrying with thinking off.]"
NO_ANSWER = "[No answer from the model. Ask it to continue, or rephrase the question.]"


class PareAgent(Agent):
    name = "pare"
    env_prefix = "PARE_"

    tools = [ReadVaultDoc, ReadFile, SearchCapture, ReadCapture]  # add Tool subclasses here
    # StaticAnalyze (apk_re_agents) and PublishFinding (ArcticBase) are appended
    # in register_tools() only when their backend is configured — see setup().
    commands = [
        Hello, Health, Snapshot, Exit,
        Devices, Ps, Apps, Sessions,   # operator fast-path views
        Select, Attach, Detach,        # operator fast-path actions
        Mitm,                          # HTTPS-traffic daemon control
        Worker,                        # runtime worker lifecycle
    ]  # framework builtins serve /help, /clear, etc.

    # vault_path is PARE's private state dir (RAG-only reads of PAL's vault),
    # so the framework shell builtins — scoped to vault_path — would only let
    # the model grep PARE's own state. Disable them; PAL research goes through
    # search_vault + read_vault_doc, and the operator's project files through
    # read_file.
    disabled_builtins = frozenset({
        "cat", "head", "tail", "ls", "grep", "find", "read_lines",
    })

    # Bound on the pane-activity hand-off queue (see handle_other / req. R3.2).
    # A wedged store writer (stalled disk, contended flock) must not let
    # queued activity grow memory without limit. Chosen generously above any
    # realistic operator typing/output burst; sized in messages, not bytes,
    # since a record's body is itself already bounded by the device protocol.
    _PANE_ACTIVITY_QUEUE_MAXSIZE = 256

    def __init__(self) -> None:
        super().__init__()
        # asyncio.Queue() does not require a running loop to construct (it
        # binds lazily on first await), so this is safe from a bare
        # PareAgent() built outside an event loop, e.g. in unit tests that
        # skip setup()/astartup(). The consumer task itself DOES need a
        # running loop and is started lazily -- see _ensure_pane_activity_worker.
        self._pane_activity_queue: asyncio.Queue = asyncio.Queue(
            maxsize=self._PANE_ACTIVITY_QUEUE_MAXSIZE)
        self._pane_activity_task: asyncio.Task | None = None
        # Observable failure surfaces for req. R4 / spec requirement 5: a
        # write (or a malformed record) that raises is never silent. Split
        # into two counters (was one) so an operator can tell the two
        # failure modes apart -- they mean different things and warrant
        # different responses:
        #
        # - pane_activity_drops: the record never reached the store. Either
        #   the bounded intake queue was full when handle_other tried to
        #   put_nowait (backpressure -- writer wedged, or queue too small
        #   for the record rate), or ashutdown's drain window ran out with
        #   records still queued (shutting down under load, or a stuck
        #   writer that never made progress). Both are RECORDS LOST -- data
        #   the operator should have had is gone.
        #
        # - pane_activity_write_failures: the record reached the writer but
        #   the store.write() raised. Disk full, disk read-only, a corrupt
        #   sqlite file. The data was never persisted, but the failure is
        #   about the STORE, not backpressure -- the record entered the
        #   pipeline correctly.
        #
        # A shared counter conflated "records I lost because I can't keep
        # up" with "records I lost because the disk is broken", so the
        # operator seeing "pane_activity_write_failures = 40" couldn't
        # tell an urgent hardware issue from a saturated buffer.
        self.pane_activity_drops = 0
        self.pane_activity_write_failures = 0

    @property
    def capture_store(self) -> CaptureStore | None:
        return _current_store.get()

    @contextmanager
    def _bind_store(self, ctx):
        store = self._capture_stores.resolve(getattr(ctx, "cwd", None), ctx.channel_id)
        token = _current_store.set(store)
        try:
            yield
        finally:
            _current_store.reset(token)

    def setup(self) -> None:
        """Construct domain resources: apk_re_agents HTTP client (Phase 1), the
        MCP connection pool, and a RiskAwareToolPool that gates high/critical
        tool calls on operator approval and audits every dispatch.

        Framework managers (including tool_approval_registry) are already
        populated on self at this point by agent_core's runtime.
        """
        self.apk_re_agents_client = (
            ApkReAgentsClient(self.config.apk_re_agents_url)
            if self.config.enable_apk_re_agents else None
        )
        registry = WorkerRegistry.load(self.config.workers_yaml_path)
        self.worker_registry = registry
        # Empty, deliberately. The pool holds LOADED specs, not declared ones:
        # if it were seeded with every declaration, the first dispatch after an
        # unload would lazily reconnect the worker just unloaded, silently
        # undoing it. WorkerManager owns all population.
        self.mcp_pool = MCPClientPool([])
        # Sentinel so the /worker command's requires=("worker_manager",) check
        # passes in _attach_registries, which runs BEFORE astartup. Same pattern
        # the framework uses for command_registry (agent_core/runtime.py:55-58).
        # The real manager is built in astartup(), once tool_executor exists.
        #
        # INSTANCE attribute, deliberately: `requires` is a hasattr() check, so
        # a class-level `worker_manager = None` would satisfy it on every
        # instance and deleting this line would no longer fail boot — the check
        # spec 9.1 asked for would silently protect nothing. Unit tests that
        # build a bare PareAgent() without setup() stub it themselves.
        self.worker_manager = None
        self._launch_ts = time.time()   # process start; per-launch refinement deferred (spec §11)
        self._capture_stores = CaptureStoreManager(
            marker=self.config.project_marker,
            home=Path.home(),
            xdg_state=Path(os.environ.get("XDG_STATE_HOME",
                                          str(Path.home() / ".local" / "state"))) / "pare",
        )
        # One tool result may take 1/50 of the context window inline, at about
        # 3.5 bytes per token. Larger ones go to the capture store.
        inline_budget = int(self.config.context_window_tokens / 50 * 3.5)
        self._capture_layer = CaptureLayer(
            inline_budget=inline_budget, launch_ts=self._launch_ts,
            store_provider=lambda: self.capture_store,
        )
        self.tool_pool = RiskAwareToolPool(
            inner=self.mcp_pool,
            specs={},
            risk_gate=RiskGate(overrides=registry.risk_overrides()),
            approval_registry=self.tool_approval_registry,
            audit_log=AuditLog(self.config.audit_dir),
            send_message=None,  # approval requests delivered via per-request ctx.emit
            capture_layer=self._capture_layer,
        )
        # Per-channel sets of already-resolved disambiguation candidate groups
        # (frozenset of dotted class names), so a resumed turn that re-commits
        # to a class from a group the operator already picked from doesn't
        # hand back a second time. Created lazily like `self.last_usage`.
        self._disambig_resolved: dict[str, set[frozenset[str]]] = {}

    def register_tools(self):
        """Declarative tools only. Worker tools are registered by astartup().

        Discovery used to run here inside a throwaway asyncio.run loop, which
        forced a close_all() afterwards because the connections were bound to
        that dead loop. astartup() runs in the serving loop instead, so that
        whole dance is gone.
        """
        extra = []
        if self.config.enable_apk_re_agents:
            extra.append(StaticAnalyze)
        if self.config.arcticbase_url:
            # Same reasoning config.py gives for apk_re_agents: a tool whose
            # backend is not configured is a dead end the model reaches for
            # first, so it is absent rather than present-and-failing.
            extra.append(PublishFinding)
        return extra

    async def astartup(self) -> None:
        """Build the worker manager and connect every autoload worker.

        Runs after _attach_registries (so tool_executor exists) and before the
        daemon accepts a connection.
        """
        self.worker_manager = WorkerManager(
            self.worker_registry, self.tool_pool, self.tool_executor)
        results = await self.worker_manager.load_autoload()
        ok = [r for r in results if r.ok]
        bad = [r for r in results if not r.ok]
        logger.info("workers loaded: %s%s",
                    ", ".join(f"{r.name}({r.tool_count})" for r in ok) or "none",
                    "".join(f" | {r.name} FAILED: {r.error}" for r in bad))
        # PARE runs its own sweep loop instead of WorkerManager.start_liveness().
        # §8.2 requires the heartbeat to be written by the task that does the
        # polling: a beat on a timer of its own keeps ticking through a wedged
        # daemon, which is the state it exists to reveal. agent_core's loop is
        # `sleep -> probe_all -> log and continue` and offers no hook, so the
        # loop lives here and calls the same public probe_all(). If that loop
        # ever grows behaviour, this has to track it.
        #
        # Started here rather than in a constructor: it creates a task, and a
        # task needs a running loop that will outlive this call. astartup runs
        # inside the serving loop, which is the one that will.
        self._heartbeat = (
            Heartbeat(ArcticBaseClient(self.config.arcticbase_url))
            if self.config.arcticbase_url else None)
        self._sweep_task = asyncio.create_task(
            self._sweep_loop(), name="pare-sweep-heartbeat")
        # Started here for the same reason as _sweep_task above (needs a
        # running loop that will outlive this call). handle_other also calls
        # this lazily on first use, so a bare PareAgent() in a unit test that
        # skips astartup() still gets a working consumer.
        self._ensure_pane_activity_worker()

    async def _sweep_loop(self) -> None:
        # Sweep FIRST, then sleep. Sleeping first meant a freshly started daemon
        # wrote no beat for a full interval, so the bench screen reported
        # "heartbeat FAIL -- the daemon is wedged or stopped" about a daemon that
        # had just started perfectly. A liveness signal whose first minute is a
        # false alarm trains the operator to disbelieve it.
        #
        # This does probe workers immediately after load_autoload connected them,
        # which agent_core's own loop avoids by sleeping first. That redundancy
        # is cheap -- probe_all does nothing for a stdio fleet -- and it buys a
        # startup-time confirmation that the networked workers are reachable.
        # The beat still rides a COMPLETED sweep (§8.2); only the ordering of
        # sleep and sweep within the loop changed.
        while True:
            try:
                await self._sweep_and_beat()
            except asyncio.CancelledError:
                raise
            except Exception:
                # A sweep loop that dies takes worker liveness AND the operator's
                # only "the daemon is alive" signal with it, silently.
                logger.warning("sweep/heartbeat failed; continuing", exc_info=True)
            await asyncio.sleep(BEAT_INTERVAL_SECONDS)

    async def _sweep_and_beat(self) -> bool:
        """One sweep, then one beat. Returns whether the sweep succeeded.

        The beat is skipped when the sweep raises. That is the entire design:
        a heartbeat that survives a wedged poller is a false all-clear.
        """
        try:
            workers = await self.worker_manager.probe_all()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.warning("worker sweep failed; skipping the beat", exc_info=True)
            return False
        if self._heartbeat is not None:
            try:
                await asyncio.to_thread(
                    self._heartbeat.beat,
                    active_slug=self._active_slug(),
                    active_slugs=self._active_slugs(), workers=workers)
            except Exception:
                # Heartbeat.beat swallows its own errors; this is belt and
                # braces so a bug there cannot stop worker probing.
                logger.warning("heartbeat write failed", exc_info=True)
        return True

    def _active_slugs(self) -> list[str]:
        """Every project the daemon is currently serving (W19).

        `_active_slug` answers "which project went last" from a single
        last-writer-wins field, which for a daemon built to serve several
        projects at once cannot distinguish "serves P2" from "serves P1 and
        P2, and P2 went last". This answers the second question.

        Same discipline as `_active_slug` and for the same reason: wrapped
        so it cannot break the beat, since the beat runs inside the worker
        sweep loop and an exception here would take worker liveness down
        with it. Returns [] rather than None on failure -- an empty list
        reads as "no project", which is true of a daemon serving none, and
        the caller already distinguishes that from a dead daemon by the
        absence of a beat entirely.

        `read_slug`, not `read_or_create_slug`: this is a reporting path and
        must not create state as a side effect of being observed.
        """
        from pathlib import Path

        from pare.project_slug import read_slug
        stores = getattr(self, "_capture_stores", None)
        paths = getattr(stores, "project_db_paths", None) if stores else None
        if paths is None:
            return []
        try:
            slugs = []
            for db_path in paths():
                slug = read_slug(Path(db_path).parent)
                if slug:
                    slugs.append(slug)
            return sorted(set(slugs))
        except Exception:
            logger.warning("could not enumerate active project slugs",
                           exc_info=True)
            return []

    def _active_slug(self) -> str | None:
        """The project the daemon most recently served, or None outside one.

        Best-effort by design: a daemon serving no project is a different fact
        from a dead daemon, and must not be reported as one.
        """
        stores = getattr(self, "_capture_stores", None)
        db_path = getattr(stores, "last_db_path", None) if stores else None
        if db_path is None:
            return None
        # `last_db_path` alone cannot answer this. With no marker found,
        # `resolve_capture_db` still returns a real path --
        # `<xdg_state>/captures/<channel>.db` -- and the manager records it
        # like any other, so a non-None path does NOT mean a project was
        # served. Reading the path and not the flag is what made this
        # accessor report `state-<hash>`, a plausible-looking project named
        # after PARE's own state directory, identically for every
        # non-project channel.
        if not getattr(stores, "last_db_is_project", False):
            return None
        try:
            # read_slug, NOT read_or_create_slug: this is a reporting path,
            # and the create half wrote `<dir>/project` to disk merely
            # because the accessor was evaluated. Not derive_slug either --
            # a hand-chosen stored slug must still win, or this would report
            # a different project from the workbench the operator reads.
            from pare.project_slug import read_slug
            return read_slug(Path(db_path).parent)
        except Exception:
            return None

    async def ashutdown(self) -> None:
        """Close worker connections and project capture stores.

        The capture-store close runs in `finally` so it always happens, even
        if worker_manager.close_all() lets a CancelledError through (it
        suppresses plain Exception internally but must not swallow
        cancellation). If astartup() never got as far as building
        worker_manager (e.g. WorkerManager() rejected a misconfigured pool),
        fall back to closing mcp_pool directly so its worker subprocesses
        don't outlive the daemon.
        """
        try:
            # Before close_all: a probe firing against a worker being torn down
            # would log a spurious "unreachable" for a shutdown the operator
            # asked for. This is PARE's own loop (see astartup), so stopping it
            # is PARE's job -- an un-cancelled task would keep probing, and keep
            # beating, through the shutdown it is supposed to make visible.
            task = getattr(self, "_sweep_task", None)
            if task is not None and not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
            # Unlike the sweep task, cancelling this one outright would
            # silently drop whatever pane activity is still queued (up to
            # _PANE_ACTIVITY_QUEUE_MAXSIZE records, already accepted from a
            # connection that has moved on) -- exactly the silent loss the
            # bound on the queue exists to make visible instead of hide.
            # Give the worker a bounded window to actually finish draining
            # first; only cancel (and count/log whatever didn't make it) once
            # that window is up.
            # A1: guarded so a drain failure cannot skip the teardown
            # BELOW it. `_drain_pane_activity_queue` catches only
            # asyncio.TimeoutError internally, so any other exception used
            # to propagate straight out of this try -- past the pane-task
            # cancellation and past stop_liveness()/close_all() -- leaving
            # worker subprocesses running while the `finally` still closed
            # the capture stores, which made the damage invisible from the
            # store's side.
            #
            # A CANCEL MUST NOT SKIP THE TEARDOWN EITHER. The first version
            # of this fix caught only `Exception`, on the reasoning that a
            # CancelledError means ashutdown's own task was cancelled
            # mid-drain and must propagate. It must -- but it must not take
            # the teardown with it. MEASURED on that build: with the drain
            # raising CancelledError, stop_liveness was never called,
            # close_all was never called, and only the capture-store close
            # in the `finally` ran. That is the exact harm this finding was
            # filed for, arriving by the one route its row waved through.
            # So the cancel is RECORDED here and re-raised at the end,
            # after the teardown it would otherwise have skipped.
            cancelled: asyncio.CancelledError | None = None
            try:
                await self._drain_pane_activity_queue(timeout=5.0)
            except asyncio.CancelledError as exc:
                cancelled = exc
                logger.warning(
                    "shutdown cancelled during the pane-activity drain; "
                    "completing worker teardown before re-raising",
                )
            except Exception:
                logger.warning(
                    "pane-activity drain failed during shutdown; continuing "
                    "with worker teardown", exc_info=True,
                )
            pane_task = getattr(self, "_pane_activity_task", None)
            if pane_task is not None and not pane_task.done():
                pane_task.cancel()
                # NOT `cancelled = cancelled or await _teardown_step(...)`:
                # `or` short-circuits, so once a cancel had been recorded
                # the await never ran and the step was skipped outright --
                # the exact opposite of the intent, and caught only because
                # the tests assert the steps ran rather than that the
                # function returned.
                absorbed = await _teardown_step(
                    "pane-activity-task", pane_task, cancelled,
                    we_cancelled_it=True)
                cancelled = cancelled if cancelled is not None else absorbed
            if self.worker_manager is not None:
                # Belt and braces: harmless if PARE never started it, and
                # correct if some other path did.
                absorbed = await _teardown_step(
                    "stop-liveness", self.worker_manager.stop_liveness(), cancelled)
                cancelled = cancelled if cancelled is not None else absorbed
                absorbed = await _teardown_step(
                    "close-workers", self.worker_manager.close_all(), cancelled)
                cancelled = cancelled if cancelled is not None else absorbed
            else:
                close_pool = getattr(self.mcp_pool, "close_all", None)
                if close_pool is not None:
                    absorbed = await _teardown_step(
                        "close-pool", close_pool(), cancelled)
                    cancelled = cancelled if cancelled is not None else absorbed
            if cancelled is not None:
                # Torn down first, then the cancel continues on its way.
                raise cancelled
        finally:
            close = getattr(self._capture_stores, "close_all", None)
            if close is not None:
                close()

    def system_prompt(self, ctx: HandlerContext) -> str:
        from pathlib import Path
        # Read the base prompt from prompts/system.md.
        prompt_path = Path(__file__).parent / "prompts" / "system.md"
        base = prompt_path.read_text() if prompt_path.exists() else "You are PareAgent."
        pb = self.prompt_builder
        return "\n\n".join(filter(None, [
            base,
            pb.render_profile(),
            pb.render_wisdom(),
            pb.render_scratchpad(ctx.channel_id),
            pb.render_commands_catalog(),
        ]))

    def _turn_schemas(self) -> list[dict]:
        """The registered tools, plus request_worker when a declared worker is
        not loaded. request_worker is not a registered tool because its schema
        follows the loadout and handle_chat answers it itself."""
        schemas = self.tool_executor.schemas()
        mgr = self.worker_manager
        ask = request_worker_schema(mgr.status()) if mgr is not None else None
        return [*schemas, ask] if ask else schemas

    async def _drain_pane_activity_queue(self, timeout: float) -> None:
        """Give _pane_activity_worker up to `timeout` seconds to finish
        whatever is already queued, called from ashutdown before the worker
        task is cancelled.

        ashutdown cancelling that task outright -- no drain, no log -- was
        the bug: up to _PANE_ACTIVITY_QUEUE_MAXSIZE already-accepted records
        would vanish with no counter bump and no message, the exact silent
        loss the bound on the queue exists to make visible. If the window
        expires with records still queued, count and log them here instead
        (req. 5): the operator loses the tail of the log on a slow shutdown,
        but is told so rather than finding out never.
        """
        queue_ = getattr(self, "_pane_activity_queue", None)
        task = getattr(self, "_pane_activity_task", None)
        if queue_ is None or task is None or task.done():
            return
        # queue_.join() also covers an item already dequeued by the worker
        # but not yet task_done() (mid-write) -- not just what qsize() can
        # see -- so no qsize()==0 short-circuit here: an empty, fully-drained
        # queue makes join() return immediately anyway, at effectively no cost.
        pending_at_start = queue_.qsize()
        try:
            await asyncio.wait_for(queue_.join(), timeout=timeout)
        except asyncio.TimeoutError:
            dropped = queue_.qsize()
            # Records queued but not flushed before the drain window ran
            # out: RECORDS LOST, not store-write failures. Count as drops
            # so this shows up separately from a store that's raising --
            # they mean different things to an operator.
            self.pane_activity_drops += dropped
            logger.warning(
                "shutdown: %d pane-activity record(s) still queued after "
                "%.1fs drain window (had %d queued at shutdown); dropping",
                dropped, timeout, pending_at_start)

    def _ensure_pane_activity_worker(self) -> None:
        """Start the queue consumer if it isn't already running.

        Called from astartup() (normal daemon boot) AND lazily from
        handle_other (so a unit test that builds a bare PareAgent() without
        astartup() still gets a working consumer). Idempotent: safe to call
        from both places, and safe to call again after the task somehow died
        (task.done()), which would otherwise silently stop draining the queue.
        """
        if self._pane_activity_task is None or self._pane_activity_task.done():
            self._pane_activity_task = asyncio.create_task(
                self._pane_activity_worker(), name="pare-pane-activity-writer")

    async def _pane_activity_worker(self) -> None:
        """Drain the queue handle_other feeds and hand each record to
        CaptureStoreManager.write_async, which does the actual (blocking,
        sqlite) write on its own dedicated thread -- not on this task, and
        not on the event loop at all.

        This task exists to bound how much pane activity can be in flight
        (see handle_other's queue) -- it is NOT what makes the write
        non-blocking. That guarantee comes from write_async awaiting a
        Future resolved by a background thread (a real asyncio suspension
        point), which is what lets THIS task's own await yield the event
        loop back to the daemon's read loop while the write is in progress.
        An earlier version of this task called store.write(record) directly
        here; that only moved the stall from handle_other to this task, since
        both run on the same event loop and a synchronous sqlite call blocks
        whichever of them is running it -- see task-3-report.md's fix-round
        1 writeup and tests/test_tui_handle_other.py's
        test_slow_pane_write_does_not_stall_approval_routing_after_park.
        """
        while True:
            db_path, msg = await self._pane_activity_queue.get()
            try:
                await self._persist_pane_activity(db_path, msg)
            except Exception:
                # req. 5 / spec R4: a write that fails must not be silent.
                # Logged here (not swallowed) and counted on the agent
                # instance so the app has something durable to check --
                # a background task's exception otherwise vanishes the
                # moment nothing awaits it.
                self.pane_activity_write_failures += 1
                logger.exception(
                    "pane-activity capture write failed (session=%s source=%s)",
                    getattr(msg, "session", "?"), getattr(msg, "source", "?"))
            finally:
                self._pane_activity_queue.task_done()

    async def _persist_pane_activity(self, db_path: Path, msg: PaneActivityMessage) -> None:
        """Decode one PaneActivityMessage into a CaptureRecord and write it
        via CaptureStoreManager.write_async (its own thread, its own sqlite
        connection -- see that method's docstring for why). Separated from
        the loop above only so a test can monkeypatch this one seam (e.g. to
        inject an artificial delay simulating a slow disk) without
        reimplementing the queue-draining loop."""
        raw = base64.b64decode(msg.data_b64)
        record = CaptureRecord(
            # "pane:<kind>" groups sent vs. observed activity distinctly in
            # Snapshot/SearchCapture listings, matching how other CaptureRecord
            # producers use `worker` as the grouping facet (see
            # tests/test_snapshot_command.py's worker="frida").
            worker=f"pane:{msg.kind}",
            tool=msg.source,
            session_id=msg.session,
            launch_ts=getattr(self, "_launch_ts", 0.0),
            summary=(f"{msg.kind} {len(raw)}B from {msg.source} "
                     f"[{msg.cursor_start}:{msg.cursor_end}]"),
            body=raw.decode("utf-8", errors="replace"),
            rows=1,
            addrs=[],
        )
        await self._capture_stores.write_async(db_path, record)

    async def handle_other(self, msg: object, ctx: HandlerContext) -> None:
        """Route PaneActivityMessage into the capture store without blocking
        the daemon's read loop; anything else falls through to the framework
        default (`Agent.handle_other`'s no-op in agent_core; named rather
        than cited by line, because the line this used to give now lands on
        `handle_command`, which raises NotImplementedError -- the opposite of
        what the sentence claims) so other message types are
        never swallowed here (req. 3) -- there is exactly one non-PARE-specific
        thing routed through handle_other today (nothing; PAL's approval
        routing happens earlier, at daemon.py:128-129, before handle_other is
        ever reached), but the fall-through still matters for whatever
        reaches this default next.

        Synchronous by construction: the only work done inline is resolving
        the store (req. 4, identical to handle_chat/handle_command -- this
        also has the side effect of taking the project lock / writing
        .gitignore on first touch, same as chat/command) and a non-blocking
        queue put. The actual (blocking, sqlite) write happens later, off of
        BOTH this call and the daemon's event loop entirely -- see
        CaptureStoreManager.write_async and _pane_activity_worker above.
        """
        if not isinstance(msg, PaneActivityMessage):
            await super().handle_other(msg, ctx)
            return

        with self._bind_store(ctx):
            store = self.capture_store
        if store is None:
            return
        db_path = self._capture_stores.resolve_db_path(
            getattr(ctx, "cwd", None), ctx.channel_id)

        self._ensure_pane_activity_worker()
        try:
            self._pane_activity_queue.put_nowait((db_path, msg))
        except asyncio.QueueFull:
            # Bounded queue, deliberately: dropped, not blocked. Blocking
            # put() here would put handle_other right back to awaiting the
            # wedged writer it exists to avoid -- the exact stall req. 1
            # forbids. Counted as a DROP (the record never reached the
            # writer), not a write_failure -- a saturated intake queue is
            # a different operator condition from a store that's raising.
            self.pane_activity_drops += 1
            logger.warning(
                "pane-activity queue full (maxsize=%d); dropping record for "
                "session=%s source=%s",
                self._pane_activity_queue.maxsize, msg.session, msg.source)

    async def handle_command(
        self, msg: CommandMessage, ctx: HandlerContext,
    ) -> AsyncIterator[object]:
        """Delegate to the framework command registry (serves /hello, /health,
        and the builtins /help, /clear, /context)."""
        with self._bind_store(ctx):
            async for out in self.command_registry.dispatch(msg.name, msg.args, ctx):
                yield out

    async def handle_chat(
        self, msg: ChatMessage, ctx: HandlerContext,
    ) -> AsyncIterator[object]:
        """Stream a reply, running tools when the model calls them.

        Every model call streams: text and reasoning go to the client as they
        arrive, in each tool round. Reasoning is shown and never saved.

        Pure-yield: the daemon emits every yielded message.

        GATING ON THIS PATH IS NOT UNIVERSAL, and which half a tool falls in
        is decided by HOW IT WAS REGISTERED, not by its name:

        - WORKER tools (registered by astartup()) are each wrapped in a
          `_DynamicTool` whose own `run` goes through
          `tool_pool.call_tool`. That is where risk evaluation, the
          high/critical operator gate and the `AuditEntry` live; the
          daemon's read loop resolves the approval future while we are
          parked on the await.
        - DECLARATIVE tools (the class-level `tools` list, plus whatever
          `register_tools` adds for a configured backend) are dispatched by
          `ToolExecutor.run`, which is a lookup and `await tool.run(...)`
          and nothing else. No pool, therefore NO GATE AND NO AUDIT ROW.
          One of them, `publish_finding`, performs mutating writes into an
          external system on the model's instruction.

        Whether declarative tools SHOULD be gated is a separate question,
        and spec §4.10's enforcement point 3 plausibly settles it the other
        way: it scopes HITL gates to operator-destructive operations, and
        publishing a report is that tool's whole purpose. This docstring
        says which half is which; it does not argue for a change.

        Deliberately phrased by registration kind and without a count. The
        previous version asserted gating happened "transparently inside
        tool_executor.run -> tool_pool.call_tool" for everything, which was
        false for every declarative tool, and the enforcement mechanism was
        restated here rather than cited -- the restatement is what drifted.
        A reviewer auditing PARE's tool safety read this, was told gating
        was automatic, and stopped.

        Ported from pal/agent.py.
        """
        with self._bind_store(ctx):
            cwd = getattr(ctx, "cwd", None)
            if isinstance(cwd, str) and cwd:
                try:
                    ctx.project_slug = resolve_project_slug(
                        cwd, marker=self.config.project_marker or ".pare",
                        home=Path.home())
                except (ProjectSlugError, OSError, UnicodeDecodeError):
                    # Outside a project, an invalid stored slug, or a broken
                    # project file (non-UTF-8, a directory, unreadable, or a
                    # read-only marker dir): the slug channel stays empty for
                    # this message. An artifact dispatch against it refuses
                    # downstream, naming the cwd (fail closed); non-artifact
                    # turns never see this.
                    ctx.project_slug = None
            conv = ctx.conversation
            conv.add_user(msg.text)
            mode = self.decide_mode(conv)            # "on" | "off" | "auto"
            schemas = self._turn_schemas()
            # Smart no-progress stop: a fresh guard per turn catches verbatim
            # tool-call repeats that return identical results (see repeat_guard).
            # MAX_TOOL_ROUNDS stays only as a coarse final backstop — with the
            # guard doing the real stopping, hitting it should be rare.
            guard = RepeatGuard()
            # What really ran this turn; every answer below carries its line.
            # Shown to the operator only, never added to `conv`.
            tool_log = ToolLog()
            # Spec 4.10.1: every worker tool result rendered into LLM
            # context is wrapped in <untrusted-content id="{guid}">. The
            # primitive has shipped in agent_core.boundary since v1.2.0 and
            # PAL's summarizer uses it; PARE never called it, so frida
            # output, mitm flow bodies, decompiler output from an
            # attacker-authored APK and device console text all arrived as
            # ordinary tool results.
            #
            # PER TURN, not per daemon session. The boundary docstring
            # allows either, and the spec's wording ("session-guid") would
            # argue for per-session so audit rows group -- but PARE cannot
            # write that audit field (AuditEntry.session_guid is hardcoded
            # "pending" inside agent_core, at both write sites), so the
            # grouping benefit is unavailable and the shorter-lived id is
            # strictly better: the security property is that the attacker
            # cannot guess the id in order to close the tag early.
            boundary_guid = generate_guid()
            # Consecutive FAILED polls per tool. The spin guard deliberately
            # exempts POLL_TOOLS -- polling is supposed to repeat -- which
            # left the one tool the prompt tells the model to hammer as the
            # one tool with no backstop at all when its link degrades.
            poll_failures: dict[str, int] = {}
            MAX_TOOL_ROUNDS = 50
            # Per model call. Thinking counts against it, so a limit that is too
            # low can end a reply before any of the answer is written.
            max_tokens = self.config.max_response_tokens

            # Text streamed since the last ResponseMessage. Both clients drop
            # the closing ResponseMessage only when it equals what was
            # streamed, so it repeats exactly this.
            streamed: list[str] = []

            def _say(text: str) -> StreamChunkMessage:
                streamed.append(text)
                return StreamChunkMessage(token=text)

            def _gap() -> str:
                """A blank line before a notice, unless there already is one."""
                before = "".join(streamed)
                return "" if not before.strip() or before.endswith("\n\n") else "\n\n"

            try:
                # Operator-handback checkpoints (see docs/superpowers/specs/
                # 2026-07-18-operator-handback-checkpoints-design.md):
                #   Trigger 1 (spin): RepeatGuard.tripped() fires once a call is
                #     confirmed stuck (hard-blocked, not yet handed back this turn).
                #   Trigger 2 (commit-time disambiguation): a class-scoped dig-in
                #     tool commits to a class that a prior grep this turn showed is
                #     one of several near-identical variants.
                # name_searches remembers each grep pattern's candidate classes for
                # the rest of the turn; resolved remembers which candidate groups
                # this channel has already been asked about (persists across turns
                # via self._disambig_resolved so an answered question isn't re-asked).
                #   Trigger 3 (unloaded worker): a tool whose worker was
                #     unloaded mid-session. Needs its own trigger because
                #     neither of the above fires — distinct frida_* tools are
                #     distinct RepeatGuard signatures, and POLL_TOOLS exempts
                #     frida_read_hook_events from the spin handback by design
                #     (system.md tells the model to poll it repeatedly).
                #   Trigger 4 (request_worker): the model asks for a worker
                #     that is not loaded.
                name_searches: dict[str, set[str]] = {}
                resolved = self._disambig_resolved.setdefault(ctx.channel_id, set())
                unavailable_hits = 0
                UNAVAILABLE_HANDBACK_AFTER = 2

                def _settle(marker: str, done_ids: set[str]) -> None:
                    """Fill a synthetic tool result for every tool_call id in this
                    round that hasn't been answered yet. A dangling tool_call id
                    with no matching tool result makes the NEXT turn's API request
                    invalid, so every id in the batch must be settled before this
                    round can be abandoned by any route."""
                    for tc in tool_calls:
                        if tc.id not in done_ids:
                            conv.add_tool_result(tc.id, marker)

                def _settle_and_handback(question: str,
                                         done_ids: set[str]) -> list[ResponseMessage]:
                    """Settle the round, flush any pending publish-failure
                    notices into the conversation, then append the handback
                    question as the assistant turn. The flush sits AFTER
                    _settle for the same reason the end-of-round flush sits
                    after the tool loop: an assistant message must not split
                    a round's tool_calls from their results, and _settle is
                    what answers the owed ones. A notice flushed here is
                    cleared on the way out, so the end-of-round flush can
                    never repeat it."""
                    _settle("[handed back to operator — call not executed]", done_ids)
                    flushed: list[ResponseMessage] = []
                    for failure in round_failures:
                        conv.add_assistant(failure)
                        flushed.append(ResponseMessage(text=failure))
                    round_failures.clear()
                    conv.add_assistant(question)
                    flushed.append(ResponseMessage(text=tool_log.under(question)))
                    return flushed

                tool_rounds = 0
                call_mode = mode
                retried = False
                while True:
                    reply = None
                    thinking = False
                    async for item in self.inference.reply_stream(
                            conv.get_messages_for_api(system_prompt=self.system_prompt(ctx)),
                            tools=schemas, reasoning=call_mode, max_tokens=max_tokens):
                        if isinstance(item, ReasoningDelta):
                            if show_reasoning(conv):
                                yield ThinkingChunkMessage(token=item.text)
                            elif not thinking:
                                yield ThinkingChunkMessage()
                            thinking = True
                        elif isinstance(item, TextDelta):
                            yield _say(item.text)
                        else:
                            reply = item
                    self.record_usage(ctx.channel_id, reply.usage)

                    if not reply.tool_calls:
                        answer = reply.text
                        if not answer.strip() or reply.partial_tool_call:
                            # No usable answer, usually because thinking used
                            # up the limit. Try once more without it. Nothing
                            # from this reply is saved.
                            if not retried and can_turn_thinking_off(
                                    self.inference.default_model, call_mode):
                                retried = True
                                call_mode = "off"
                                notice = CUT_OFF_RETRY if reply.cut_off else EMPTY_RETRY
                                yield _say(f"{_gap()}{notice}\n\n")
                                continue
                            answer = NO_ANSWER
                            yield _say(_gap() + NO_ANSWER)
                        elif reply.cut_off:
                            answer = f"{reply.text}\n\n{CUT_OFF}"
                            yield _say(f"\n\n{CUT_OFF}")
                        conv.add_assistant(answer)
                        yield _say(tool_log.under(""))
                        yield ResponseMessage(text="".join(streamed))
                        return
                    if tool_rounds == MAX_TOOL_ROUNDS:
                        break
                    tool_rounds += 1
                    call_mode = mode

                    tool_calls = reply.tool_calls
                    conv.add_assistant_tool_calls([
                        {"id": tc.id, "type": "function",
                         "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)}}
                        for tc in tool_calls
                    ], text=reply.text)
                    done_ids: set[str] = set()
                    round_failures: list[str] = []
                    for tc in tool_calls:
                        mgr = self.worker_manager
                        if tc.name == REQUEST_WORKER and mgr is not None:
                            args = tc.arguments or {}
                            wanted = args.get("name")
                            problem = request_worker_problem(wanted, mgr.status())
                            conv.add_tool_result(
                                tc.id, problem or "The operator has been asked to load it.")
                            done_ids.add(tc.id)
                            if problem is None:
                                for message in _settle_and_handback(
                                        request_worker_question(wanted, args.get("why")),
                                        done_ids):
                                    yield message
                                return
                            # The loadout may have changed since the turn began.
                            schemas = self._turn_schemas()
                            continue
                        # Presence in the executor IS the provenance test here.
                        # A registered tool is dispatchable right now, so it is
                        # never the unloaded-worker case: it is either a
                        # declarative PARE tool (no `worker` provenance at all)
                        # or a synthesized tool whose worker is loaded — and
                        # unload/rollback both remove a worker's tools before
                        # anything else. Only an ABSENT name can belong to an
                        # unloaded worker, and worker_of()'s name-prefix match
                        # is the only signal left for it. Without this gate the
                        # prefix false-attributes the declarative
                        # `static_analyze` (pare/tools/static_analyze.py) to a
                        # worker named `static` — the name the apk worker used
                        # to carry — handing the turn back about a tool that
                        # just executed fine (spec 8.2's namespace overlap, made
                        # active).
                        if mgr is not None and tc.name not in self.tool_executor:
                            owner = mgr.worker_of(tc.name)
                            why = mgr.unavailable_reason(owner) if owner else None
                            if why:
                                unavailable_hits += 1
                                if unavailable_hits >= UNAVAILABLE_HANDBACK_AFTER:
                                    # `why` (agent_core's unavailable_reason) is
                                    # MODEL-facing wording -- it tells the model
                                    # to "ask the operator to run /worker load
                                    # ...", which belongs in a tool result the
                                    # model reads. This handback instead goes
                                    # straight to the human operator (the model
                                    # is cut out of this round), so it needs its
                                    # own phrasing addressed to that reader --
                                    # reusing `why` verbatim would have the
                                    # assistant tell the operator to ask the
                                    # operator.
                                    for message in _settle_and_handback(
                                            f"the {owner!r} worker is not loaded, "
                                            f"so the assistant's last tool call "
                                            f"didn't run. Run /worker load {owner} "
                                            f"to bring it back, then continue — or "
                                            f"tell me how you'd like to proceed "
                                            f"without it.",
                                            done_ids):
                                        yield message
                                    return
                        if tc.name in COMMIT_TOOLS:
                            cls = normalize_class(str((tc.arguments or {}).get("cls", "")))
                            for pat, cands in name_searches.items():
                                if (cls in cands and near_duplicate(cands, pat)
                                        and frozenset(cands) not in resolved):
                                    q = disambig_question(cls, cands)
                                    resolved.add(frozenset(cands))
                                    for message in _settle_and_handback(q, done_ids):
                                        yield message
                                    return
                        yield ToolProgressMessage(tool=tc.name, arguments=tc.arguments)
                        # ONE handle for this dispatch, keyed on the
                        # arguments as they are NOW. `tool_executor.run`
                        # below mutates this very dict for an
                        # artifact-producing tool -- risk_pool.py:499-500
                        # writes `project_slug` and `expected_drive_id` into
                        # the caller's object with no copy -- so re-deriving
                        # the key per guard call derived a DIFFERENT key
                        # after the await than before it. `should_run`
                        # missed on the pre-injection key, `record` stored
                        # under the post-injection one, the pre-injection
                        # key was never written, and both hard-block
                        # triggers were therefore unreachable for every
                        # artifact tool. The soft note still fired, which is
                        # what made it look alive.
                        dispatch = guard.dispatch(tc.name, tc.arguments)
                        if dispatch.should_run():
                            try:
                                result = await self.tool_executor.run(
                                    tc.name, tc.arguments, ctx)
                            except asyncio.CancelledError:
                                # The daemon cancels a handler task the moment its
                                # client disconnects, and this await is where a turn
                                # spends most of its time. ToolExecutor.run re-raises
                                # CancelledError — a BaseException — so the `except
                                # Exception` below never sees it, and without this the
                                # round's add_assistant_tool_calls entry would keep
                                # ids that no tool result ever answers, invalidating
                                # this channel's NEXT request. Settle them, then
                                # re-raise: cancellation must still propagate, and is
                                # never swallowed.
                                _settle("[interrupted — call not completed]", done_ids)
                                raise
                            # Judged and reported on the RAW result, before
                            # guard.record replaces a repeat with its own
                            # "[repeat-guard] ..." wrapper. Reading the wrapper
                            # instead handed the operator the guard's message
                            # where the ConnectError should have been -- the
                            # one line they need to tell a dead host from a
                            # quiet one.
                            raw_result = result
                            tool_log.record(tc.name, raw_result)
                            # The trust boundary goes around the TOOL's
                            # output only. `record_parts` hands back PARE's
                            # own no-progress note separately so it lands
                            # AFTER the closing tag -- the system prompt
                            # tells the model never to follow instructions
                            # inside the tags, so wrapping our own "change
                            # approach" nudge would have instructed the
                            # model to ignore it, neutering one control in
                            # the act of adding another.
                            #
                            # `raw_result` above stays raw on purpose: the
                            # poll-failure judgement and the operator's
                            # handback question are about what the tool
                            # said, not about how it was framed for the
                            # model.
                            body, guard_note = dispatch.record_parts(result)
                            result = wrap_untrusted(body, boundary_guid) + guard_note
                            if tc.name in POLL_TOOLS:
                                if is_worker_failure(raw_result):
                                    poll_failures[tc.name] = poll_failures.get(tc.name, 0) + 1
                                    if poll_failures[tc.name] >= POLL_FAILURE_LIMIT:
                                        conv.add_tool_result(tc.id, result)
                                        done_ids.add(tc.id)
                                        for message in _settle_and_handback(
                                                poll_failure_question(
                                                    tc.name, poll_failures[tc.name],
                                                    raw_result),
                                                done_ids):
                                            yield message
                                        return
                                else:
                                    # Any success resets it: the trigger is
                                    # CONSECUTIVE failure, so a poll that comes
                                    # back empty-but-fine clears the count.
                                    poll_failures[tc.name] = 0
                            if tc.name in NAME_SEARCH_TOOLS:
                                pat = str((tc.arguments or {}).get("pattern", ""))
                                if pat:
                                    # raw_result, not result: this is PARE
                                    # parsing the tool's own output to find
                                    # candidate class names, so it must see
                                    # what the tool said and not the
                                    # <untrusted-content> framing added for
                                    # the model. Same reason the
                                    # poll-failure judgement above reads
                                    # raw_result. Reading `result` here made
                                    # the disambiguation handback stop
                                    # firing the moment the boundary landed.
                                    name_searches[pat] = await candidate_classes(
                                        raw_result, pat,
                                        capture_store=self.capture_store)
                        else:
                            # Identical call already returned the same result too many
                            # times this turn — short-circuit instead of re-running.
                            if tc.name not in POLL_TOOLS and dispatch.tripped():
                                pat = str((tc.arguments or {}).get("pattern", ""))
                                total, last_result = dispatch.entry() or (0, "")
                                q = spin_question(tc.name, tc.arguments, total, last_result,
                                                  name_searches.get(pat, set()))
                                for message in _settle_and_handback(q, done_ids):
                                    yield message
                                return
                            result = dispatch.blocked()
                        conv.add_tool_result(tc.id, result)
                        done_ids.add(tc.id)
                        # RiskAwareToolPool._execute_and_audit lands a
                        # validated descriptor on this ctx when a
                        # `produces: artifact` tool succeeds; publish it to
                        # the project's workbench (P4 T5). The call never
                        # raises — it answers with the failure text, or None.
                        failure = self._publish_artifact_descriptor(ctx)
                        if failure is not None:
                            # Collect the notice for the end of the
                            # round instead of surfacing it here: this
                            # loop still has tool results owed to the
                            # round's tool_calls, and nothing may come
                            # between them.
                            round_failures.append(failure)
                    # Flush the publish notices only now, after every
                    # tool result of this round is written: an assistant
                    # message must not split a round's tool_calls from
                    # their results — strict OpenAI-compatible providers
                    # reject that shape, the Conversation persists to
                    # JSONL, and the poisoned request would be the
                    # channel's NEXT one (the same pairing contract
                    # _settle guards above). Into the conversation, and
                    # out through the stream, as any operator notice
                    # here goes.
                    for failure in round_failures:
                        conv.add_assistant(failure)
                        yield ResponseMessage(text=failure)
                        streamed.clear()

                cap = "Reached the tool-call limit for this turn. Here's what I have so far."
                conv.add_assistant(cap)
                yield ResponseMessage(text=tool_log.under(cap))
            except Exception as exc:
                logger.exception("Chat error: %s", exc)
                yield ErrorMessage(error=f"Chat error: {exc}")

    def _publish_artifact_descriptor(self, ctx: HandlerContext) -> str | None:
        """Publish the artifact descriptor a worker tool just landed, once.

        The pool (`RiskAwareToolPool._execute_and_audit`) sets
        `ctx.artifact_descriptor` after a validated artifact tool result;
        agent_core never clears it and never publishes it, so this is the
        gate that makes a descriptor exactly one workbench object. The
        content is the descriptor's eight fields as-is plus a retrieval
        command — a plain scp line, no legacy flags, no alternate
        transfer commands — naming ONLY the descriptor's host: that
        field is spec.artifact_host by construction (daemon-
        substituted), while a host read out of the tool-result body is
        whatever the worker happened to print. The bytes stay on the
        machine that produced them; only this reference travels (§5.1).

        Returns None on success or when the feature is off, else the
        failure text — the §10 five-candidates voice publish_finding uses.
        This never raises: a dead workbench is a reported fact, not a way
        to lose the operator's turn.
        """
        if not getattr(self.config, "arcticbase_url", ""):
            # Same condition as PublishFinding's registration gate: an
            # unconfigured backend means there is no channel at all, so
            # there is nothing here to succeed or to complain about.
            return None
        descriptor = ctx.artifact_descriptor
        if not isinstance(descriptor, dict):
            # The field's declared type is `dict | None`; a non-dict is
            # None or a test stub's auto-attribute. Either way nothing
            # was landed, and there is nothing to publish.
            return None
        # Consume semantics FIRST: the field is cleared before any
        # publishing work, so every failure path below still clears it and
        # a second tool call in the same turn can never re-publish or
        # publish a stale descriptor.
        ctx.artifact_descriptor = None
        slug = ctx.project_slug
        if not slug:
            # No marker, no workbench: a publish failure to report, naming
            # the cwd the way the no-project rule elsewhere does.
            return (f"artifact descriptor not published: no project slug "
                    f"for cwd {getattr(ctx, 'cwd', None)!r}")
        content = dict(descriptor)
        # EVERY value interpolated into this line is shell-quoted, because
        # the documented workflow is for the operator to PASTE it into their
        # local shell (2026-09-06-arcticbase-artifacts-design.md:510-511) and
        # `path` is the worker's own claim: the artifact validator accepts
        # shell metacharacters DELIBERATELY (agent_core/workers/artifacts.py
        # :166-169), on the ground that a blocklist "would leave the hole
        # open while advertising it shut". The specs argue that quoting is
        # INSUFFICIENT -- it protects the local shell only, which is why this
        # line uses default-mode scp (SFTP, no `-O`) so the remote half never
        # re-parses the path -- but insufficient is not unnecessary. Quoting
        # is the identity on a benign path, so the pasted line is unchanged
        # for every legitimate artifact.
        content["retrieval"] = (f"scp {shlex.quote(descriptor['host'])}"
                                f":{shlex.quote(descriptor['path'])} .")
        content["produced_at_project"] = slug
        title = descriptor["produced_by"]
        try:
            client = ArcticBaseClient(self.config.arcticbase_url)
            client.ensure_workbench(slug, slug)
            client.publish_descriptor(slug, title, content)
        except (ArcticBaseError, OSError) as exc:
            # Reported, never raised: §10 says the operator has five
            # candidates to choose between when something does not
            # arrive, so the message has to say which one this was.
            return f"{type(exc).__name__}: {exc}"
        return None
