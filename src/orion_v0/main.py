from orion_v0.config import load_config
from orion_v0.inference.client import InferenceClient


def main() -> None:
    settings = load_config()
    client = InferenceClient(settings.inference)

    try:
        reply = client.chat(
            [{"role": "user", "content": "Hi"}]
        )
        print(reply)
    finally:
        client.close()


if __name__ == "__main__":
    main()
