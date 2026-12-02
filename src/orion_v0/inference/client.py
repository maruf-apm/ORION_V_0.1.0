# import libraries
import logging
import time

import httpx

from orion_v0.config import InferenceConfig
from orion_v0.errors import InferenceError

logger = logging.getLogger(__name__)


class InferenceClient:
    """Client for interacting with the local inference server."""

    def __init__(self, settings: InferenceConfig) -> None:
        self._settings = settings

        self._http = httpx.Client(
            base_url=settings.base_url,
            timeout=settings.timeout,
        )

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self._settings.model,
            "messages": messages,
            "temperature": self._settings.generation.temperature,
            "max_tokens": self._settings.generation.max_tokens,
        }
        logger.debug(
            "Sending chat request: model=%s messages=%d",
            self._settings.model,
            len(messages),
        )
        started = time.perf_counter()

        try:
            response = self._http.post(
                "/v1/chat/completions",
                json=payload,
            )
            response.raise_for_status()

        except httpx.TimeoutException as exc:
            raise InferenceError(
                f"Request timed out after {self._settings.timeout}s."
            ) from exc

        except httpx.ConnectError as exc:
            raise InferenceError(
                f"Cannot connect to {self._settings.base_url}. "
                "Is the llama.cpp server running?"
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise InferenceError(
                f"Server returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:200]}"
            ) from exc

        except httpx.RequestError as exc:
            raise InferenceError(f"Network error: {exc}.") from exc


        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]

        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise InferenceError("Unexpected response format from server") from exc

        if not isinstance(content, str):
            raise InferenceError("Model returned non-text content")

        elapsed = time.perf_counter() - started
        logger.info("Chat completed in %.2fs (%d chars)", elapsed, len(content))
        return content

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
