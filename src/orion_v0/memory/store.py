import logging
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from orion_v0.errors import DatabaseError
from orion_v0.memory.models import Conversation, Message

logger = logging.getLogger(__name__)

TITLE_MAX_CHARS = 50


@dataclass(frozen=True)
class ConversationSummary:
    id: int
    title: str
    updated_at: datetime
    message_count: int

def make_title(text: str) -> str:
    """Build a short title from the first user message."""
    single_line = " ".join(text.split())
    if len(single_line) <= TITLE_MAX_CHARS:
        return single_line
    return single_line[: TITLE_MAX_CHARS -3] + "..."

class ConversationStore:
    """All database access for conversations and messages."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save_exchange(
            self,
            conversation_id: int | None,
            user_text: str,
            assistant_text: str,
    ) -> int:
        """Save one user/assistant exchange. Create the conversation if needed.
        Returns the conversation id.
        """
        try:
            with self._session_factory() as session:
                if conversation_id is None:
                    conv = Conversation(title=make_title(user_text))
                    session.add(conv)
                    session.flush() # sends the INSERT so conv.id exists
                else:
                    conv = session.get(Conversation, conversation_id)
                    if conv is None:
                        raise DatabaseError(
                            f"Conversation {conversation_id} does not exist."
                        )

                session.add(
                    Message(conversation_id=conv.id, role="user", content=user_text)
                )
                session.add(
                    Message(
                        conversation_id=conv.id,
                        role="assistant",
                        content=assistant_text,
                    )
                )
                conv.updated_at = func.now()
                session.commit()
                return conv.id
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save the conversation.") from exc

    def list_conversations(self, limit: int = 20) -> list[ConversationSummary]:
        """Return the most receltly active conversations, newest first."""
        stmt = (
            select(
                Conversation.id,
                Conversation.title,
                Conversation.updated_at,
                func.count(Message.id),
            )
            .outerjoin(Message, Message.conversation_id == Conversation.id)
            .group_by(Conversation.id)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
        try:
            with self._session_factory() as session:
                rows = session.execute(stmt).all()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not list conversations.") from exc

        return [
            ConversationSummary(
                id=row[0],
                title=row[1] or "(untitled)",
                updated_at=row[2],
                message_count=row[3],
            )
            for row in rows
        ]

    def get_messages(self, conversation_id: int) -> list[dict[str, str]] | None:
        """Return a conversation's messages in order, or None if it does not exist."""

        try:
            with self._session_factory() as session:
                if session.get(Conversation, conversation_id) is None:
                    return None
                rows = session.execute(
                    select(Message.role, Message.content)
                    .where(Message.conversation_id == conversation_id)
                    .order_by(Message.id)
                ).all()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not load the conversation.") from exc

        return [{"role": role, "content": content} for role, content in rows]


    def delete_conversation(self, conversation_id: int) -> bool:
        """Delete a conversation and its associated messages."""

        try:
            with self._session_factory() as session:
                conversation = session.get(
                    Conversation,
                    conversation_id,
                )

                if conversation is None:
                    return False

                # Delete associated messages first.
                session.execute(
                    select(Message.id)
                    .where(Message.conversation_id == conversation_id)
                )

                session.query(Message).filter(
                    Message.conversation_id == conversation_id
                ).delete(synchronize_session=False)

                session.delete(conversation)
                session.commit()

                return True

        except SQLAlchemyError as exc:
            raise DatabaseError(
                "Could not delete the conversation."
            ) from exc

