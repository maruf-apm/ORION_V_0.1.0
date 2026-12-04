import logging

from orion_v0.errors import DatabaseError, InferenceError
from orion_v0.services.chat import ChatService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "You are ORION, a helpful local AI assistant for User named 'Maruf'."

HELP_TEXT = """Commands:
    /new start a fresh conversation (/clear works too)
    /list show recent conversations
    /open <id> continue an old conversation
    /help show this help
    /clear start a fresh conversation
    /history show number of messages in this conversation
    /delete <id> delete a saved conversation
    /exit quit ORION"""

class TerminalChat:
    """Interactive terminal chat with in-memory conversation history."""

    def __init__(
            self,
            chat_service: ChatService,
            system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        self._chat_service = chat_service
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
        name = parts[0].lower()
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
        elif name == "/delete":
            self._delete_conversation(args)
        elif name == "/history":
            print(f"Messages in history: {len(self._history) -1 }\n")
        elif name == "/help":
            print(HELP_TEXT + "\n")
        else:
            print(f"Unknown command: {command}. Type /help.\n")
        return True

    def _show_conversations(self) -> None:
        try:
            conversations = self._chat_service.list_conversations()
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
            messages = self._chat_service.get_conversation(conversation_id)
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


    def _delete_conversation(self, args: list[str]) -> None:
        """Delete a saved conversation."""

        if len(args) != 1 or not args[0].isdigit():
            print("Usage: /delete <id>\n")
            return

        conversation_id = int(args[0])

        confirm = input(
            f"Delete conversation #{conversation_id}? (y/n): "
        ).strip().lower()

        if confirm != "y":
            print("Deletion cancelled.\n")
            return

        try:
            deleted = self._chat_service.delete_conversation(
                conversation_id
            )
        except DatabaseError as exc:
            logger.exception("Conversation deletion failed")
            print(f"\n[error] {exc}\n")
            return

        if not deleted:
            print(f"Conversation #{conversation_id} not found.\n")
            return

        if self._conversation_id == conversation_id:
            self.reset()

        print(f"Conversation #{conversation_id} deleted.\n")


    def _ask(self, user_text: str) -> None:
        """Send one user message and display the reply."""

        try:
            result = self._chat_service.send_message(
                self._conversation_id,
                user_text,
            )
        except InferenceError as exc:
            logger.debug("Chat turn failed", exc_info=True)
            print(f"\n[error] {exc}\n")
            return
        except DatabaseError as exc:
            logger.debug("Conversation retrieval failed", exc_info=True)
            print(f"\n[error] {exc}\n")
            return

        self._conversation_id = result.conversation_id

        print(f"\nORION: {result.reply}\n")

        if not result.saved:
            print(
                f"[warning] This exchange was not saved: "
                f"{result.save_error}\n"
            )
