import logging
from dataclasses import dataclass
from tkinter import NO

from orion_v0.errors import DatabaseError
from orion_v0.inference.client import InferenceClient
from orion_v0.memory.store import ConversationStore

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are ORION, a useful local Ai assistant."
)


@dataclass
class ChatResult:
    conversation_id: int | None
    reply: str
    saved: bool
    save_error: str | None = None


class ChatService:
    """Coordinate inference and conversation persistence."""

    def __init__(
            self,
            client: InferenceClient,
            store: ConversationStore,
            system_prompt: str = SYSTEM_PROMPT
    ) -> None:
        self._client = client
        self._store = store
        self._system_prompt = system_prompt

    def send_message(
        self,
        conversation_id: int | None,
        user_text: str,
    ) -> ChatResult:

        history = [
            {"role": "system", "content": self._system_prompt}
        ]

        if conversation_id is not None:
            messages = self._store.get_messages(conversation_id)

            if messages is None:
                raise DatabaseError(
                    f"Conversation {conversation_id} does not exist."
                )

            history.extend(messages)

        history.append({"role": "user", "content": user_text})

        reply = self._client.chat(history)

        try:
            saved_id = self._store.save_exchange(
                conversation_id,
                user_text,
                reply,
            )
        except DatabaseError as exc:
            logger.exception("Could not persist chat exchange")

            return ChatResult(
                conversation_id=conversation_id,
                reply=reply,
                saved=False,
                save_error=str(exc),
            )
        return ChatResult(
            conversation_id=saved_id,
            reply=reply,
            saved=True,
        )
    def list_conversations(self):
        return self._store.list_conversations()


    def get_conversation(self, conversation_id: int):
        return self._store.get_messages(conversation_id)


    def delete_conversation(self, conversation_id: int) -> bool:
        """Delete a saved conversation through the store."""
        return self._store.delete_conversation(conversation_id)
