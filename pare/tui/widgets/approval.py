"""Approval modal: renders a ToolApprovalRequestMessage, collects the
operator's decision, and resolves to a ToolApprovalResponseMessage --
without blocking the app's other tasks.

Spec I2: while this modal is open and unanswered, pane pollers must keep
running -- the operator's usual reason to approve a hardware call is what the
console is showing right now. A `ModalScreen` is modal for INPUT only. This
widget never awaits the operator's decision itself: pushing it
(`App.push_screen(modal, callback=...)`) returns immediately, and the
decision is delivered later through Textual's own dismiss/callback path --
`Screen.dismiss()` invokes the registered `ResultCallback`, which schedules
the callback via `MessagePump.call_next` (textual/screen.py) rather than
resuming an awaited call here. Nothing on the event loop is suspended while
the modal sits open, so pane-poller tasks scheduled elsewhere keep making
progress. See `pare/tui/app.py`'s `handle_tool_approval_request` for the
mounting side and where the callback actually sends the response.
"""
from __future__ import annotations

from agent_core.protocol import ToolApprovalRequestMessage, ToolApprovalResponseMessage
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from pare.tui.sanitize import clip_args, for_display_text


class ApprovalModal(ModalScreen[ToolApprovalResponseMessage]):
    """Collects one approve/deny decision for a `ToolApprovalRequestMessage`.

    The decision set mirrors exactly what the gate accepts -- the approval
    branch of `RiskAwareToolPool.call_tool` in `agent_core/workers/risk_pool.py`
    -- approve once, approve for session, approve with justification, deny. A
    `critical` request offers neither approve-once nor approve-for-session,
    because that same method's post-decision critical re-check does
    `if effective == "critical" and decision.approved and not justification:
    decision = DENIED`.

    NAMES, NOT LINE NUMBERS. The spans this docstring used to cite were exact
    when written against pin v1.10.0 and all of them broke at v1.12.0 -- by a
    commit whose entire diff was one line of pyproject.toml. Nothing in such a
    commit can surface a stale docstring in another file, so the citations are
    anchored to method names, which survive a pin bump. An approve-once click on a
    critical request would be silently converted to a denial server-side
    with no signal anywhere in the UI, so it must not be offered at all
    (mirrors `agent_core/adapters/cli.py:64`'s `[n/j]` options for critical
    -- justify or deny only, never the bare "y" equivalent). Approving a
    critical tool at all additionally requires a non-empty justification
    (mirrors `agent_core/adapters/cli.py:64-75`'s `bool(justification) if
    is_critical else True`).
    """

    DEFAULT_CSS = """
    ApprovalModal {
        align: center middle;
    }

    #approval-dialog {
        width: 60%;
        max-width: 80;
        height: auto;
        border: thick $error 80%;
        background: $surface;
        padding: 1 2;
    }

    #approval-buttons {
        height: auto;
        margin-top: 1;
    }

    #approval-buttons Button {
        margin-right: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "deny_unanswered", "Deny", show=True),
    ]

    def __init__(self, request: ToolApprovalRequestMessage) -> None:
        super().__init__()
        self.request = request

    @property
    def is_critical(self) -> bool:
        return self.request.effective_tier == "critical"

    def compose(self) -> ComposeResult:
        request = self.request
        with Vertical(id="approval-dialog"):
            # EVERY Static here is markup=False, and that is a property of
            # the modal rather than of these three lines: `Static`'s markup
            # default is True, which makes `[conceal]`/`[/conceal]` and
            # `[link=...]` a LANGUAGE THE RENDERER EXECUTES, and a byte
            # filter cannot defend a sink that interprets its output as a
            # language. Nothing in this modal needs markup -- every bit of
            # its styling comes from CSS -- so the whole axis is closed
            # here, and any Static added later must keep markup=False too.
            #
            # The title ALSO needs the byte filter, and the two are
            # independent: markup=False leaves raw ESC untouched (rich's own
            # strip_control_codes covers only BEL, BS, VT, FF and CR), while
            # `_UNSAFE` does not touch `[` or `]`. `worker` and `tool` arrive
            # from a worker's MCP tools/list response and no charset
            # validation on tool names exists anywhere in agent_core, so this
            # line is the first thing between a remote name and the operator
            # reading WHICH TOOL they are approving.
            yield Static(
                f"Approval required: {for_display_text(request.worker)}"
                f".{for_display_text(request.tool)}",
                id="approval-title",
                markup=False,
            )
            # The tiers are not attacker-reachable -- resolve_declared_tier
            # (agent_core/workers/risk.py:28) returns only a member of
            # _VALID_TIERS, the worker floor, or "high" -- so this carries
            # markup=False for the property above, not for a live vector.
            yield Static(
                f"declared={request.declared_tier}  effective={request.effective_tier}",
                id="approval-tiers",
                markup=False,
            )
            # Tool arguments carry attacker-influenced bytes (brief
            # requirement 3) -- always render through clip_args, exactly as
            # the CLI does (agent_core/adapters/cli.py:31-46), never
            # str(request.arguments) directly. clip_args closes the BYTE
            # axis here; markup=False above closes the other one, which
            # clip_args never could -- escaping inside clip_args would be
            # the wrong place, because widgets/transcript.py:56 renders its
            # output into a markup=False RichLog where the escapes would
            # show up as literal noise.
            yield Static(clip_args(request.arguments), id="approval-args",
                         markup=False)
            yield Input(
                placeholder="justification (required for critical)",
                id="approval-justification",
            )
            with Horizontal(id="approval-buttons"):
                if not self.is_critical:
                    yield Button("Approve once", id="approve-once", variant="success")
                    yield Button(
                        "Approve for session", id="approve-session", variant="success"
                    )
                yield Button(
                    "Approve with justification",
                    id="approve-justified",
                    variant="warning",
                )
                yield Button("Deny", id="deny", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        button_id = event.button.id
        if button_id == "approve-once":
            self._resolve(approved=True, justification=None, scope="once")
        elif button_id == "approve-session":
            self._resolve(approved=True, justification=None, scope="session")
        elif button_id == "approve-justified":
            justification = self.query_one("#approval-justification", Input).value.strip()
            approved = bool(justification) if self.is_critical else True
            self._resolve(
                approved=approved, justification=justification or None, scope="once"
            )
        elif button_id == "deny":
            self._resolve(approved=False, justification=None, scope="once")

    def action_deny_unanswered(self) -> None:
        """Closing the modal without an explicit decision (Escape) must deny,
        never leave the daemon waiting on a decision that never comes (brief
        requirement 4)."""
        self._resolve(approved=False, justification=None, scope="once")

    def _resolve(self, *, approved: bool, justification: str | None, scope: str) -> None:
        self.dismiss(
            ToolApprovalResponseMessage(
                proposal_id=self.request.proposal_id,
                approved=approved,
                justification=justification,
                scope=scope,
            )
        )
