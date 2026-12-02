import logging

from orion_v0.errors import InferenceError
from orion_v0.inference.client import InferenceClient

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "You are ORION, a helpful local AI assistant."

HELP_TEXT = """Commands:
    /help show this help
    /clear start a fresh conversation
    /history show number of messages
    /exit quit ORION"""

class TerminalChat:
    """Interactive terminal chat with in-memory conversation history."""

    def __init__(self, client: InferenceClient, system_prompt: str = SYSTEM_PROMPT) -> None:

        self._client = client
        self._system_prompt = system_prompt
        self._history: list[dict[str, str]] = []
        self.reset()

    def reset(self) -> None:
        """Start a fresh conversation containing only the systrm prompt."""
        self._history = [{"role": "system", "content": self._system_prompt}]

    def run(self) -> None:
        """Run the chat loop until the user exits."""

        while True:
            try:
                user_text = input("You: ").strip()

            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break

            if not user_text:
                continue

            if user_text.startswith("/"):
                if not self._handle_command(user_text):
                    break
                continue

            self._ask(user_text)


    def _handle_command(self, command: str) -> bool:
        """Handle a slash command. Return False if the app should exit."""

        name = command.lower()

        if name == "/exit":
            print("Goodbye.")
            return False
        elif name == "/clear":
            self.reset()
            print("Conversation cleared.\n")
        elif name == "/history":
            print(f"Messages in history: {len(self._history) -1 }\n")

        elif name == "/help":
            print(HELP_TEXT + "\n")
        else:
            print(f"Unknown command: {command}. Type /help.\n")
        return True

    def _ask(self, user_text: str) -> None:
        """Send one user message and print the reply."""

        self._history.append({"role": "user", "content": user_text})

        try:
            reply = self._client.chat(self._history)
        except InferenceError as exc:
            self._history.pop()   # keep history consistent
            logger.debug("Chat turn failed", exc_info=True)
            print(f"\n[error] {exc}\n")
            return

        self._history.append({"role": "assistant", "content": reply})
        print(f"\nORION: {reply}\n")
