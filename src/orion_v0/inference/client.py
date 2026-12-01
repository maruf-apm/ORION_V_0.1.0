# import libraries
import httpx
import logging

from orion_v0.config import InferenceConfig

logger = logging.getLogger(__name__)


class InferenceError(Exception):
    """Raised when an error occurs communicating with the inference server."""


class InferenceClient:
    """Client for interacting with the local inference server."""

    def __init__(self, config: InferenceConfig) -> None:
        self.config = config

        self.base_url = config.base_url.rstrip("/")
        self.model = config.model
        self.timeout = config.timeout

        self.http = httpx.Client(
            base_url=f"{self.base_url}/v1/",
            timeout=self.timeout,
        )
    def chat(
        self,
        messages: list[dict[str, str]],
    ) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.config.generation.temperature,
            "max_tokens": self.config.generation.max_tokens,
        }

        try:
            response = self.http.post(
                "chat/completions",
                json=payload,
            )

            logger.debug("Request URL: %s", response.request.url)
            logger.debug("HTTP status: %s", response.status_code)

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise InferenceError("Invalid response format.")

            choices = data.get("choices")

            if not isinstance(choices, list) or not choices:
                raise InferenceError("The inference server returned no choices.")

            first_choice = choices[0]

            if not isinstance(first_choice, dict):
                raise InferenceError("Invalid choice format.")

            message = first_choice.get("message")

            if not isinstance(message, dict):
                raise InferenceError("Invalid message format in server response.")

            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise InferenceError("The model returned an empty response.")
            return content.strip()

        except httpx.TimeoutException as exc:
            raise InferenceError("The inference server timed out.") from exc
        except httpx.ConnectError as exc:
            raise InferenceError("Could not connect to the inference server.") from exc
        except httpx.HTTPStatusError as exc:

            #logger.debug("HTTP status: %s", exc.response.status_code)
            #logger.debug("Server response: %s", exc.response.text)
            logger.debug("HTTP error %s: %s", exc.response.status_code, exc.response.text)

            raise InferenceError(
                f"Server returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.RequestError as exc:
            raise InferenceError(
                "An HTTP request error occurred."
            ) from exc

        except ValueError as exc:
            raise InferenceError("The server returned invalid JSON.") from exc

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


"""if __name__ == "__main__":
    messages = [
        {"role": "system", "content": "You are ORION, a helpful local AI assistant."},
        {"role": "user", "content": "Explain how python communicates HTTP Servers."},
    ]

    try:
        with InferenceClient() as llm:
            answer = llm.chat(messages)
            print("\nORION:", answer)

    except InferenceError as exc:
        print(f"\nInference error: {exc}")"""

from orion_v0.config import load_config

if __name__ == "__main__":
    settings = load_config()

    messages = [
        {
            "role": "system",
            "content": "You are ORION, a helpful local AI assistant.",
        },
        {
            "role": "user",
            "content": "Explain how Python communicates with HTTP servers.",
        },
    ]

    try:
        with InferenceClient(settings.inference) as llm:
            answer = llm.chat(messages)
            print("\nORION:", answer)

    except InferenceError as exc:
        print(f"\nInference error: {exc}")
