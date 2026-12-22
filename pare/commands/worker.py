"""/worker — operator control over which MCP workers are loaded.

Unloading is how you reclaim the context a worker's tool schemas cost in every
turn. It is blunt by design: the client disconnects and, for a stdio worker,
its process ends — so live Frida attachments and installed hooks go with it.
There is no confirmation prompt and no --force, so the command's own output is
the only warning the operator gets: it has to name what it just destroyed.

Any load or unload also changes the tool list, which changes the prompt
prefix, so the next turn reprocesses the conversation from scratch — one
noticeably slower reply. Both operations say so, because without a note an
operator would reasonably read that delay as a hang.

`reload` is unload-then-load under one lock, so a FAILED reload has already
destroyed everything an unload destroys — see `_render_reload`.
"""
from __future__ import annotations

from collections.abc import AsyncIterator

from agent_core.commands.base import Command
from agent_core.protocol.messages import ResponseMessage

from pare.commands._snapshot_render import render_table

_SUBCOMMANDS = ("list", "tools", "load", "unload", "reload")

_REPROCESS_NOTE = (
    "note: the tool list changed, so the next turn reprocesses the "
    "conversation prefix — expect one slower reply.")

# What an unload destroys. Shared by /worker unload and by a FAILED /worker
# reload, because reload's unload half runs first and unconditionally — see
# Worker._render_reload.
_DESTRUCTION_BODY_STDIO = (
    "any live attachments, sessions and installed hooks for this worker "
    "are gone; captures of earlier results remain searchable, though "
    "session ids in them are now stale.")

# The same sentence is FALSE for a networked worker, and dangerously so: it
# claims state was destroyed when it was not. Unloading an HTTP worker is a
# client-side disconnect. The remote process keeps running, and a frida
# session it holds keeps holding whatever it was attached to -- so an operator
# told "attachments are gone" may walk away from a live hook on a target.
_DESTRUCTION_BODY_REMOTE = (
    "this daemon disconnected, but the worker process is REMOTE and keeps "
    "running: any live attachments, sessions and installed hooks survive on "
    "that host and must be cleaned up there. Captures of earlier results "
    "remain searchable, and their session ids may still be live.")


def _destruction_body(transport: str | None) -> str:
    """What an unload actually destroys, which depends on who owns the process.

    Unknown transports get the remote wording: over-warning about state that
    might survive is recoverable, under-warning about a live attachment is not.
    """
    return (_DESTRUCTION_BODY_STDIO if transport == "stdio"
            else _DESTRUCTION_BODY_REMOTE)


def _state_of(s) -> str:
    """loaded / unloaded, plus the state that did not exist before liveness.

    A networked worker whose host has gone away is still `loaded` -- the
    daemon registered its tools and has not been told otherwise -- so
    reporting only that reads as healthy. UNREACHABLE is shouted because it is
    the one row an operator scanning this table needs to stop on.
    """
    if not s.loaded:
        return "unloaded"
    if getattr(s, "reachable", None) is False:
        return "UNREACHABLE"
    return "loaded"


def _where_of(s) -> str:
    """The transport column, carrying the host for networked workers.

    Folded in rather than added as a ninth column: eight already compete for
    render_table's 100-char budget (see _render_list), and "which machine" is
    a strictly more useful answer than the word "streamable_http" repeated
    down the column. The full endpoint still appears in /health and in the
    error footer below the table.
    """
    endpoint = getattr(s, "endpoint", None)
    if not endpoint:
        return s.transport
    host = endpoint.split("://", 1)[-1].split("/", 1)[0]
    return f"http {host}"


class Worker(Command):
    name = "worker"
    args = "[list | tools <name> | load <name> | unload <name> | reload <name>]"
    description = "List, load, unload or reload MCP workers without restarting."
    requires = ("worker_manager",)

    async def run(self, raw_args: str, ctx) -> AsyncIterator:
        parts = raw_args.split()
        sub = parts[0] if parts else "list"
        target = parts[1] if len(parts) > 1 else None
        mgr = getattr(ctx.agent, "worker_manager", None)

        if mgr is None:
            # requires=("worker_manager",) only proves the attribute exists at
            # boot; setup() binds it to None and astartup() replaces it with the
            # real manager. Not reachable today (the daemon binds with
            # start_serving=False and awaits astartup() before accepting), but
            # health.py and _frida.py both guard this and an AttributeError out
            # of mgr.status() would tell the operator nothing.
            yield ResponseMessage(
                text="the worker manager is not available — the daemon may "
                     "still be starting. Try /worker again in a moment.")
            return

        if sub not in _SUBCOMMANDS:
            yield ResponseMessage(
                text=f"unknown /worker subcommand {sub!r} — usage: /worker {self.args}")
            return
        if sub != "list" and target is None:
            yield ResponseMessage(text=f"usage: /worker {sub} <name>")
            return

        if sub == "list":
            yield ResponseMessage(text=self._render_list(mgr))
        elif sub == "tools":
            names = mgr.tools_of(target)
            yield ResponseMessage(
                text="\n".join(names) if names
                else f"{target} is not loaded (or exposes no tools) — /worker list")
        elif sub == "load":
            yield ResponseMessage(text=self._render_load(await mgr.load(target)))
        elif sub == "unload":
            # Resolved before the unload so the copy describes what the
            # unload just did -- not because the worker becomes unavailable.
            # It does not: `_unload_locked` drops the executor, the pool
            # spec, the loaded-map entry and the reachable flag, and never
            # touches `_registry`, which is what `status()` iterates -- so an
            # unloaded worker is still listed (loaded=False, tool_count=0,
            # transport set) and `_transport_of` would return the identical
            # value afterwards. Verified by reading the installed manager.
            #
            # The ordering is therefore REDUNDANT HERE, and kept for symmetry
            # with the reload branch below, where the equivalent snapshot is
            # genuinely required. It is also the safe direction: a future
            # manager that did drop the spec on unload would degrade this to
            # None, which the wording over-warns for rather than under-warns.
            transport = self._transport_of(mgr, target)
            yield ResponseMessage(
                text=self._render_unload(await mgr.unload(target), transport))
        else:
            # Snapshot what is about to be destroyed BEFORE the call: reload's
            # unload half runs first and removes the tools unconditionally, but
            # a failed reload's WorkerOpResult carries only the load half's
            # (zero) counts, so the result alone cannot say what went away.
            was_loaded = bool(mgr.is_loaded(target))
            doomed = len(mgr.tools_of(target) or [])
            yield ResponseMessage(
                text=self._render_reload(await mgr.reload(target), was_loaded,
                                         doomed, self._transport_of(mgr, target)))

    @staticmethod
    def _render_list(mgr) -> str:
        statuses = mgr.status()
        rows = []
        for s in statuses:
            rows.append({
                "worker": s.name,
                "state": _state_of(s),
                "tools": str(s.tool_count) if s.loaded else "-",
                "transport": _where_of(s),
                "floor": s.risk_default,
                "boot": "auto" if s.autoload else "manual",
                "tags": ", ".join(s.capability_tags),
                "last error": s.last_error or "",
            })
        table = render_table(rows)
        # Eight columns competing for render_table's row budget clip
        # `last error` down to about the error's class, so the table cell
        # never shows the filesystem path an operator needs in order to fix a
        # stale `command:` in workers.yaml. The footer is the only place that
        # path surfaces in /worker list, so it is appended in full -- and only
        # when at least one worker actually has an error, so a healthy fleet
        # stays a clean table.
        #
        # NO LENGTH IS QUOTED HERE ON PURPOSE. An earlier version of this
        # comment asserted that such a message is "well over 100 chars on its
        # own"; measured, the production string is
        # `str(FileNotFoundError)` = `[Errno 2] No such file or directory:
        # '<path>'`, which is 91-93 chars for the current workers.yaml paths
        # -- under the budget, not over it. The class-prefixed form that
        # would exceed it is produced only by the BaseException rollback and
        # the non-FileNotFoundError branch, neither of which a stale path
        # reaches. The footer's justification never needed the number: it is
        # that the CELL clips and the footer does not, which stays true at
        # any message length and at any future budget.
        errors = [(s.name, s.last_error) for s in statuses if s.last_error]
        if not errors:
            return table
        footer = "\n".join(f"{name}: {err}" for name, err in errors)
        return f"{table}\n\n{footer}"

    @staticmethod
    def _transport_of(mgr, name: str) -> str | None:
        """The worker's transport, for copy that is only true on one of them.

        Best-effort: rendering must never fail because a status lookup did.
        None flows through to the remote wording, which over-warns rather
        than under-warns.
        """
        try:
            for st in mgr.status():
                if st.name == name:
                    return st.transport
        except Exception:
            pass
        return None

    @staticmethod
    def _render_load(res) -> str:
        if not res.ok:
            return f"{res.op} {res.name} failed [{res.error_kind}]: {res.error}"
        return (f"{res.op}ed {res.name} — {res.tool_count} tools available.\n"
                f"{_REPROCESS_NOTE}")

    @staticmethod
    def _render_unload(res, transport: str | None = None) -> str:
        # WorkerManager.unload() removes the worker from the executor and the
        # pool BEFORE attempting the (timeout-bounded) disconnect — see its
        # docstring: "everything before the disconnect is unconditional and
        # cannot hang". So the tools are already gone whether or not the
        # disconnect itself finishes in time; only the disconnect's own
        # outcome is conditional. Claiming "client disconnected" on a
        # disconnect_timeout would contradict the very warning printed right
        # after it, which says the process may still be running.
        disconnect_state = "client disconnected" if res.ok else "disconnect did not complete"
        head = f"unloaded {res.name} — {res.tool_count} tools removed, {disconnect_state}."
        # The tool-list mutation above is unconditional, so the reprocess note
        # applies regardless of whether the disconnect itself succeeded.
        tail = _REPROCESS_NOTE if res.ok else f"WARNING [{res.error_kind}]: {res.error}\n{_REPROCESS_NOTE}"
        return f"{head}\n{_destruction_body(transport)}\n{tail}"

    @staticmethod
    def _render_reload(res, was_loaded: bool, doomed: int,
                       transport: str | None = None) -> str:
        """A failed reload has UNLOAD's consequences and LOAD's shape.

        WorkerManager.reload runs _unload_locked FIRST, and that removes the
        tools and the pool spec unconditionally before either half can fail.
        So rendering a failed reload through _render_load — a bare
        "reload frida failed [spawn_failed]: ..." — invites the operator to
        read "failed" as "unchanged", when in fact the tools are gone, every
        live attachment died with the process, and the next turn reprocesses.
        Say what actually happened, and distinguish the two failure
        directions: WorkerOpResult.error carries an "unload half failed:"
        prefix when the load half was never reached.
        """
        if res.ok:
            return (f"{res.op}ed {res.name} — {res.tool_count} tools available.\n"
                    f"{_REPROCESS_NOTE}")
        head = f"{res.op} {res.name} failed [{res.error_kind}]: {res.error}"
        if not was_loaded:
            # The unload half was a no-op, so this is a plain failed load: it
            # destroyed nothing and the tool list never changed. No warning,
            # and no reprocess note (see
            # test_failed_load_does_not_claim_a_reprocess_is_coming).
            return (f"{head}\n{res.name} was not loaded before this reload, "
                    f"so nothing was destroyed.")
        if str(res.error or "").startswith("unload half failed:"):
            # Both wordings keep "may still be running" -- that phrase IS the
            # property being asserted (do not imply the process died). The
            # remote variant only adds WHICH machine to go look on, which is
            # the part that was missing and sent operators hunting locally.
            where = ("its process may still be running"
                     if transport == "stdio" else
                     "its process is REMOTE and may still be running on that host")
            state = (f"WARNING: the unload half removed {res.name}'s {doomed} tools "
                     f"before its disconnect was attempted, and the load half never "
                     f"ran — {res.name} is now unloaded, but {where}.")
        else:
            state = (f"WARNING: the unload half had already completed, so {res.name} "
                     f"is now UNLOADED — its {doomed} tools are gone and the load "
                     f"half did not bring them back. Fix the cause above, then "
                     f"/worker load {res.name}.")
        return f"{head}\n{state}\n{_destruction_body(transport)}\n{_REPROCESS_NOTE}"
