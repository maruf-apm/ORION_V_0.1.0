import logging

from orion_v0.errors import DatabaseError, InferenceError
from orion_v0.inference.client import InferenceClient
from orion_v0.memory.store import ConversationStore

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "You are ORION, a helpful local AI assistant for User named 'Maruf'."

HELP_TEXT = """Commands:
    /new start a fresh conversation (/clear works too)
    /list show recent conversations
    /open <id> continue an old conversation
    /help show this help
    /clear start a fresh conversation
    /history show number of messages in this conversation
    /exit quit ORION"""

class TerminalChat:
    """Interactive terminal chat with in-memory conversation history."""

    def __init__(
            self,
            client: InferenceClient,
            store: ConversationStore,
            system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        self._client = client
        self._store = store
        self._system_prompt = system_prompt
        self._history: list[dict[str, str]] = []
        self._conversation_id: int | None = None
        self.reset()

    def reset(self) -> None:
        """Start a fresh, unsaved conversaion."""
        self._history = [{"role": "system", "content": self._system_prompt}]
        self._conversation_id = None

    def run(self) -> None:
        print("ORION terminal. Type /help for commands.\n")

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
        parts = command.split()
        name = command.lower()
        args = parts[1:]

        if name == "/exit":
            print("Goodbye.")
            return False
        elif name in ("/new", "/clear"):
            self.reset()
            print("New conversation started.\n")
        elif name == "/list":
            self._show_conversations()
        elif name == "/open":
            self._open_conversation(args)
        elif name == "/history":
            print(f"Messages in history: {len(self._history) -1 }\n")
        elif name == "/help":
            print(HELP_TEXT + "\n")
        else:
            print(f"Unknown command: {command}. Type /help.\n")
        return True

    def _show_conversations(self) -> None:
        try:
            conversations = self._store.list_converstions()
        except DatabaseError as exc:
            logger.debug("List faild", exc_info=True)
            print(f"\n[error] {exc}\n")
            return

        if not conversations:
            print("No saved conversations yet.\n")
            return

        print()
        for conv in conversations:
            when = conv.updated_at.astimezone().strftime("%Y-%m-%d %H:%M")
            print(f" #{conv.id:<4} {when} {conv.message_count:>3} msgs {conv.title}")
        print("\nUse /open <id> to continue one. \n")

    def _open_conversation(self, args: list[str]) -> None:
        if len(args) != 1 or not args[0].isdigit():
            print("Usage: /open <id> (see /list for ids)\n")
            return

        conversation_id = int(args[0])
        try:
            messages = self._store.get_messages(conversation_id)
        except DatabaseError as exc:
            logger.debug("Open faild", exc_info=True)
            print(f"\n[error] {exc}\n")
            return
        if messages is None:
            print(f"No conversation with id {conversation_id}.\n")
            return

        self._history = [{"role": "system", "content": self._system_prompt}, *messages]
        self._conversation_id = conversation_id

        print(f"\n--- Conversation #{conversation_id} ({len(messages)} messages) ---")
        for message in messages:
            speaker = "You" if message["role"] == "user" else "ORION"
            print(f"{speaker}: {message['content']}\n")
        print("--- You can continue from here ---\n")

    def _ask(self, user_text: str) -> None:
        """Send one user message and print the reply and save the exchange."""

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

        try:
            self._conversation_id = self._store.save_exchange(
                self._conversation_id, user_text, reply
            )
        except DatabaseError as exc:
            logger.debug("Save failed", exc_info=True)
            print(f"[warning] This exchange was not saved: {exc}\n")
