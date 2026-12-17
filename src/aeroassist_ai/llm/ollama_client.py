import logging
import httpx
from collections.abc import Iterator
from ollama import Client, ResponseError

from aeroassist_ai.core.config import settings
from aeroassist_ai.llm.prompts import AIRLINE_SYSTEM_PROMPT


logger = logging.getLogger("aeroassist")


class OllamaService:
    """Service responsible for communicating with Ollama."""

    def __init__(self) -> None:
        self.client = Client(
            host=settings.ollama_base_url,
            timeout=settings.ollama_timeout_seconds,
        )

    def chat (
            self,
            prompt: str,
            history: list[dict[str, str]] | None = None,
    ) -> Iterator[str]:
        """Stream the LLM response chunk by chunk."""

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        logger.info(
            "Sending streaming request to model: %s",
            settings.ollama_model,
        )

        # 1. system Intructions

        messages = [
            {
                "role":"system",
                "content": AIRLINE_SYSTEM_PROMPT,
            }
        ]

        # 2. Previous conversation
        if history:
            messages.extend(history[-20:])

        # 3. Current user message 
        messages.append(
            {
                "role":"user",
                "content": prompt,
            }
        )

        try:
            # Request streaming response
            stream = self.client.chat(
                model=settings.ollama_model,
                messages=messages,
                options={
                    "temperature":0.2,
                },
                stream=True,
            )

            # Receive each generated chunk
            for chunk in stream:
                content = chunk.message.content or ""

                if content:
                    yield content

            logger.info("Streaming response completed successfully.")

        except (ConnectionError, httpx.HTTPError) as exc:
            logger.exception("Could not connect to Ollama.")

            raise RuntimeError(
                "Could not connect to Ollama. "
                "Please check whether the Ollama server is running."
            ) from exc

        except ResponseError as exc:
            logger.exception("Ollama returned an API error.")

            raise RuntimeError(
                f"Ollama API error: {exc.error}"
            ) from exc