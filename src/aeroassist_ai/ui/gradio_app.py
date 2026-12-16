
import html
import logging

import gradio as gr

from aeroassist_ai.core.config import settings
from aeroassist_ai.core.logging_config import setup_logging

from aeroassist_ai.database.repository import (
    initialize_database,
    create_conversation,
    add_message,
    get_messages,
    list_conversations,
)

from aeroassist_ai.llm.ollama_client import OllamaService


logger = logging.getLogger("aeroassist")


# ==========================================
# CHAT HTML RENDERER
# ==========================================

def render_chat(history: list[dict] | None) -> str:
    """Render conversation messages using custom HTML."""

    if not history:
        return """
        <div class="aero-welcome">
            <div class="welcome-icon">✈</div>
            <h1>How can I help you today?</h1>
            <p>Your intelligent airline travel assistant.</p>
        </div>
        """

    rendered_messages = []

    for message in history:

        role = message.get("role")
        content = message.get("content", "")

        if role not in {"user", "assistant"}:
            continue

        # Escape HTML to prevent content injection
        safe_content = html.escape(str(content))
        safe_content = safe_content.replace("\n", "<br>")

        if role == "user":

            rendered_messages.append(
                f"""
                <div class="message-row user-row">
                    <div class="user-bubble">
                        {safe_content}
                    </div>
                </div>
                """
            )

        else:

            rendered_messages.append(
                f"""
                <div class="message-row assistant-row">

                    <div class="assistant-avatar">✈</div>

                    <div class="assistant-content">

                        <div class="assistant-name">
                            AeroAssist
                        </div>

                        <div class="assistant-bubble">
                            {safe_content}
                        </div>

                    </div>

                </div>
                """
            )

    return (
        '<div class="aero-chat-scroll">'
        + "".join(rendered_messages)
        + "</div>"
    )


# ==========================================
# CONVERSATION DROPDOWN
# ==========================================

def history_dropdown(selected_id: str | None = None):
    """Build dropdown choices from SQLite."""

    conversations = list_conversations()

    choices = []

    for conversation in conversations[:30]:

        title = conversation["title"]

        updated_at = conversation["updated_at"]

        display_time = updated_at.replace("T", " ")[:16]

        label = f"{title} · {display_time}"

        choices.append(
            (label, conversation["id"])
        )

    return gr.Dropdown(
        choices=choices,
        value=selected_id,
        label="Recent conversations",
        show_label=False,
        interactive=True,
        filterable=True,
        container=False,
        elem_id="history-selector",
    )


# ==========================================
# LOAD EXISTING CONVERSATION
# ==========================================

def open_conversation(conversation_id: str | None):
    """Load a selected conversation from SQLite."""

    if not conversation_id:
        return None, render_chat([])

    messages = get_messages(conversation_id)

    logger.info(
        "Loaded conversation with %d messages.",
        len(messages),
    )

    return conversation_id, render_chat(messages)


# ==========================================
# CREATE NEW CHAT
# ==========================================

def start_new_chat():
    """Start a fresh conversation."""

    logger.info("New conversation requested.")

    return (
        None,
        render_chat([]),
        history_dropdown(None),
    )


# ==========================================
# AI RESPONSE FUNCTION
# ==========================================

def create_response_function(ai: OllamaService):
    """Create persistent streaming chat handler."""

    def respond(
        message: str,
        conversation_id: str | None,
    ):

        clean_message = (message or "").strip()

        if not clean_message:

            existing_history = (
                get_messages(conversation_id)
                if conversation_id else []
            )

            yield (
                "",
                conversation_id,
                render_chat(existing_history),
                gr.skip(),
            )

            return

        try:

            # Create a conversation only when
            # the user sends the first message.
            if conversation_id is None:

                conversation_id = create_conversation()

                previous_history = []

            else:

                previous_history = get_messages(
                    conversation_id
                )

            # Save customer message first
            add_message(
                conversation_id,
                "user",
                clean_message,
            )

            visible_history = previous_history + [
                {
                    "role": "user",
                    "content": clean_message,
                }
            ]

            # Show user message immediately
            yield (
                "",
                conversation_id,
                render_chat(visible_history),
                history_dropdown(conversation_id),
            )

            logger.info(
                "Processing conversation: %s",
                conversation_id,
            )

            answer_chunks = []

            # Generate streaming response
            for chunk in ai.chat(
                prompt=clean_message,
                history=previous_history,
            ):

                answer_chunks.append(chunk)

                current_answer = "".join(answer_chunks)

                display_history = visible_history + [
                    {
                        "role": "assistant",
                        "content": current_answer,
                    }
                ]

                yield (
                    "",
                    conversation_id,
                    render_chat(display_history),
                    gr.skip(),
                )

            answer = "".join(answer_chunks).strip()

            if not answer:
                answer = (
                    "I could not generate a response. "
                    "Please try again."
                )

            # Persist completed AI response
            add_message(
                conversation_id,
                "assistant",
                answer,
            )

            # Load final data from the database
            final_history = get_messages(
                conversation_id
            )

            yield (
                "",
                conversation_id,
                render_chat(final_history),
                history_dropdown(conversation_id),
            )

            logger.info(
                "Conversation saved successfully: %s",
                conversation_id,
            )

        except Exception:

            logger.exception(
                "Persistent chat request failed."
            )

            error_message = (
                "Sorry, something went wrong. "
                "Please try again."
            )

            # Try to save a visible error response
            try:

                if conversation_id:

                    add_message(
                        conversation_id,
                        "assistant",
                        error_message,
                    )

                    final_history = get_messages(
                        conversation_id
                    )

                else:
                    final_history = []

            except Exception:

                logger.exception(
                    "Could not save error message."
                )

                final_history = []

            yield (
                "",
                conversation_id,
                render_chat(final_history),
                gr.skip(),
            )

    return respond


# ==========================================
# APPLICATION
# ==========================================

def launch() -> None:
    """Launch AeroAssist with persistent chat history."""

    setup_logging(settings.log_level)

    logger.info("Starting AeroAssist web application.")

    # Initialize database
    initialize_database()

    # Initialize local AI
    ai = OllamaService()

    respond = create_response_function(ai)

    dark_theme = gr.themes.Base(
        primary_hue="emerald",
        neutral_hue="zinc",
    )

    with gr.Blocks(
        title="AeroAssist AI",
    ) as demo:

        # Store only the active conversation ID
        current_conversation = gr.State(None)

        with gr.Row(elem_id="app-shell"):

            # SIDEBAR
            with gr.Column(
                scale=0,
                min_width=255,
                elem_id="sidebar",
            ):

                gr.HTML(
                    """
                    <div class="brand">
                        <div class="brand-icon">✈</div>
                        <span>AeroAssist</span>
                    </div>
                    """
                )

                new_chat = gr.Button(
                    "＋  New chat",
                    elem_id="new-chat",
                    variant="secondary",
                )

                gr.HTML(
                    """
                    <div class="sidebar-label">
                        WORKSPACE
                    </div>

                    <div class="nav-item active">
                        <span>◉</span> Airline Support
                    </div>

                    <div class="sidebar-divider"></div>

                    <div class="sidebar-label">
                        CHAT HISTORY
                    </div>
                    """
                )

                # Persistent conversations dropdown
                recent_chats = history_dropdown()

                gr.HTML(
                    '<div class="sidebar-divider"></div>'
                )

                gr.HTML(
                    """
                    <div class="model-status">
                        <span class="status-dot"></span>
                        Local AI Connected
                    </div>
                    """
                )

                gr.Markdown(
                    f"""
                    **Model:** `{settings.ollama_model}`

                    **Runtime:** Ollama Local
                    """
                )

                gr.HTML(
                    """
                    <div class="sidebar-footer">
                        <div class="footer-avatar">AA</div>
                        <div>
                            <div class="footer-title">
                                AeroAssist AI
                            </div>
                            <div class="footer-subtitle">
                                Development Edition
                            </div>
                        </div>
                    </div>
                    """
                )

            # MAIN CHAT
            with gr.Column(
                scale=1,
                elem_id="main-panel",
            ):

                with gr.Row(elem_id="topbar"):

                    gr.HTML(
                        """
                        <div class="topbar-title">
                            AeroAssist AI
                            <span>Airline Customer Support</span>
                        </div>
                        """
                    )

                    gr.HTML(
                        """
                        <div class="online-badge">
                            <span class="status-dot"></span>
                            Online
                        </div>
                        """
                    )

                chat_view = gr.HTML(
                    value=render_chat([]),
                    elem_id="chat-transcript",
                )

                with gr.Row(elem_id="composer-row"):

                    message_box = gr.Textbox(
                        placeholder="Message AeroAssist...",
                        lines=1,
                        max_lines=5,
                        show_label=False,
                        container=False,
                        elem_id="message-input",
                        scale=1,
                    )

                    send_button = gr.Button(
                        "↑",
                        variant="primary",
                        elem_id="send-button",
                        scale=0,
                    )

                gr.HTML(
                    """
                    <div class="disclaimer">
                        AeroAssist can make mistakes.
                        Verify important travel information.
                    </div>
                    """
                )

                gr.HTML(
                    '<div class="quick-title">TRY ASKING</div>'
                )

                with gr.Row(elem_id="quick-prompts"):

                    flight_prompt = gr.Button(
                        "✈ Flight help",
                        size="sm",
                    )

                    baggage_prompt = gr.Button(
                        "▣ Baggage rules",
                        size="sm",
                    )

                    booking_prompt = gr.Button(
                        "＋ Booking help",
                        size="sm",
                    )

        # Common submit inputs and outputs
        chat_inputs = [
            message_box,
            current_conversation,
        ]

        chat_outputs = [
            message_box,
            current_conversation,
            chat_view,
            recent_chats,
        ]

        # Submit using Enter
        message_box.submit(
            fn=respond,
            inputs=chat_inputs,
            outputs=chat_outputs,
            concurrency_limit=1,
            concurrency_id="chat-generation",
        )

        # Submit using Send button
        send_button.click(
            fn=respond,
            inputs=chat_inputs,
            outputs=chat_outputs,
            concurrency_limit=1,
            concurrency_id="chat-generation",
        )

        # Start new chat
        new_chat.click(
            fn=start_new_chat,
            outputs=[
                current_conversation,
                chat_view,
                recent_chats,
            ],
            queue=False,
        )

        # Load selected previous conversation
        recent_chats.input(
            fn=open_conversation,
            inputs=recent_chats,
            outputs=[
                current_conversation,
                chat_view,
            ],
        )

        # Quick prompts
        flight_prompt.click(
            fn=lambda: "I need help with my flight.",
            outputs=message_box,
            queue=False,
        )

        baggage_prompt.click(
            fn=lambda: "Please explain airline baggage rules.",
            outputs=message_box,
            queue=False,
        )

        booking_prompt.click(
            fn=lambda: "I need help with my flight booking.",
            outputs=message_box,
            queue=False,
        )

    demo.queue()

    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        inbrowser=True,
        show_error=True,
        theme=dark_theme,
    )


if __name__ == "__main__":
    launch()
