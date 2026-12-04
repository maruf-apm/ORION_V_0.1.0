import logging
import sys

from dotenv import load_dotenv

from orion_v0.config import PROJECT_ROOT, load_config
from orion_v0.errors import ConfigError, DatabaseError
from orion_v0.inference.client import InferenceClient
from orion_v0.interfaces.terminal import TerminalChat
from orion_v0.logging_setup import setup_logging
from orion_v0.memory.db import (
    build_engine,
    build_session_factory,
    check_connection,
    init_db,
)
from orion_v0.memory.store import ConversationStore
from orion_v0.services.chat import ChatService

logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    load_dotenv(PROJECT_ROOT / ".env")

    try:
        settings = load_config()
    except ConfigError as exc:
        logger.error("%s", exc)
        return 1

    logger.info("Configuration loaded (provider=%s)", settings.inference.provider)

    try:
        engine = build_engine(settings.database)
        check_connection(engine)
        init_db(engine)
    except DatabaseError as exc:
        logger.error("%s", exc)
        logger.debug("Database startup failure", exc_info=True)
        return 1

    store = ConversationStore(build_session_factory(engine))

    try:
        with InferenceClient(settings.inference) as client:
            chat_service = ChatService(
                client=client,
                store=store,
            )

            TerminalChat(chat_service).run()
    finally:
        engine.dispose()
    return 0

if __name__ == "__main__":
    sys.exit(main())
