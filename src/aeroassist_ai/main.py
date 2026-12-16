import logging

from aeroassist_ai.core.config import settings
from aeroassist_ai.core.logging_config import setup_logging
from aeroassist_ai.llm.ollama_client import OllamaService


def main() -> None:
    """Start the AeroAssist interactive chatbot."""

    setup_logging(settings.log_level)

    logger = logging.getLogger("aeroassist")

    logger.info("Application: %s", settings.app_name)
    logger.info("Environment: %s", settings.app_env)
    logger.info("Configured model: %s", settings.ollama_model)

    ai = OllamaService()

    # Store conversation history
    conversation_history: list[dict[str, str]] = []

    print("\n========================================")
    print("       WELCOME TO AEROASSIST AI")
    print("========================================")
    print("Your Airline Customer Support Assistant")
    print("Type 'exit' to end the conversation.")
    print("========================================")

    logger.info("Interactive chat started.")

    while True:

        try:
            user_input = input("\nYou: ").strip()

        except (KeyboardInterrupt, EOFError):
            print("\nAeroAssist AI: Goodbye! Safe travels.")
            logger.info("Chat interrupted by user.")
            break

        if not user_input:
            continue

        if user_input.lower() in {"exit", "quit", "bye"}:
            print("\nAeroAssist AI: Goodbye! Safe travels.")
            logger.info("User ended the conversation.")
            break

        try:
            # Display response as it arrives
            print("\nAeroAssist AI: ", end="", flush=True)

            answer_chunks: list[str] = []

            for chunk in ai.chat(
                prompt=user_input,
                history=conversation_history,
            ):
                print(chunk, end="", flush=True)
                answer_chunks.append(chunk)

            print()

            # Combine all chunks into one answer
            answer = "".join(answer_chunks).strip()

            # Save complete conversation
            conversation_history.extend(
                [
                    {
                        "role": "user",
                        "content": user_input,
                    },
                    {
                        "role": "assistant",
                        "content": answer,
                    },
                ]
            )

            # Keep recent conversation
            conversation_history = conversation_history[-20:]

        except (RuntimeError, ValueError) as exc:
            print()
            logger.error("Chat error: %s", exc)


if __name__ == "__main__":
    main()