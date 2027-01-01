"""Exit: /exit does what the builtin /quit does."""
from agent_core.commands.builtin import Quit


class Exit(Quit):
    name = "exit"
    description = "End the session (same as /quit)"
