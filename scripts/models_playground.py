from dotenv import load_dotenv
from sqlalchemy import select

from orion_v0.config import PROJECT_ROOT, load_config
from orion_v0.memory.db import build_engine, build_session_factory, init_db
from orion_v0.memory.models import Conversation, Message

load_dotenv(PROJECT_ROOT / ".env")
settings = load_config()

engine = build_engine(settings.database)
init_db(engine)
SessionLocal = build_session_factory(engine)

with SessionLocal() as session:
    conv = Conversation(title="Playground chat")
    conv.messages.append(Message(role="user", content="Hello ORION"))
    conv.messages.append(Message(role="assistant", content="Hi! How can I help?"))
    session.add(conv)
    session.commit()
    print("Created:", conv)

with SessionLocal() as session:
    rows = session.scalars(select(Conversation).order_by(Conversation.created_at.desc()))
    for c in rows:
        print(f"[{c.created_at:%Y-%m-%d %H:%M:%S}] #{c.id} {c.title} ({len(c.messages)} messages)")
        for m in c.messages:
            print(f" {m.role}: {m.content}")

engine.dispose()
