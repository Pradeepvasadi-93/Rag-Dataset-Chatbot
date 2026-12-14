
import os
import uuid
import requests
import streamlit as st


# -------------------------------
# Configuration
# -------------------------------

API_URL = os.getenv(
    "CHAT_API_URL",
    "http://127.0.0.1:8000/chat/"
)

st.set_page_config(
    page_title="MVGR College AI Assistant",
    page_icon="🎓",
    layout="centered",
)


# -------------------------------
# Session State
# -------------------------------

if "conversations" not in st.session_state:
    st.session_state.conversations = {}

if "active_conversation" not in st.session_state:
    st.session_state.active_conversation = None

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


def create_conversation():
    conversation_id = str(uuid.uuid4())

    st.session_state.conversations[conversation_id] = {
        "title": "New conversation",
        "messages": [],
    }

    st.session_state.active_conversation = conversation_id


if st.session_state.active_conversation is None:
    create_conversation()


active_chat = st.session_state.conversations[
    st.session_state.active_conversation
]

messages = active_chat["messages"]


# -------------------------------
# Sidebar
# -------------------------------

with st.sidebar:

    st.title("🎓 MVGR Assistant")

    st.write(
        "Your AI-powered assistant for "
        "MVGR College information."
    )

    st.divider()

    if st.button(
        "➕ New Chat",
        use_container_width=True,
    ):
        create_conversation()
        st.rerun()

    st.subheader("💬 Chat History")

    conversations = list(
        st.session_state.conversations.items()
    )

    for conversation_id, conversation in reversed(conversations):

        title = conversation["title"]

        if st.button(
            f"💬 {title}",
            key=f"chat_{conversation_id}",
            use_container_width=True,
            type=(
                "primary"
                if conversation_id == st.session_state.active_conversation
                else "secondary"
            ),
        ):
            st.session_state.active_conversation = conversation_id
            st.rerun()

    st.divider()

    st.subheader("About")

    st.write(
        "Ask questions about admissions, "
        "courses, fees, placements, facilities "
        "and academics."
    )

    if st.button(
        "🗑️ Clear Current Chat",
        use_container_width=True,
    ):
        active_chat["messages"] = []
        active_chat["title"] = "New conversation"
        st.rerun()


# -------------------------------
# Main Header
# -------------------------------

st.title("🎓 MVGR College Assistant")

st.caption(
    "Ask anything about MVGR College. "
    "Get answers powered by AI and college knowledge."
)

st.divider()


# -------------------------------
# Suggested Questions
# -------------------------------

if not messages:

    st.subheader("How can I help you?")

    suggestions = [
        "What is the B.Tech admission process?",
        "What entrance exam is required?",
        "What courses are offered at MVGR?",
        "What placement opportunities are available?",
    ]

    for question in suggestions:

        if st.button(
            question,
            use_container_width=True,
        ):
            st.session_state.pending_question = question
            st.rerun()


# -------------------------------
# Display Conversation
# -------------------------------

for message in messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            sources = message.get("sources", [])

            if sources:

                with st.expander("📚 View sources"):

                    for source in sources:

                        st.markdown(
                            f"**Source {source.get('source_number')}**"
                        )

                        st.write(
                            f"FAQ ID: {source.get('faq_id') or 'N/A'}"
                        )

                        st.write(
                            f"Document: {source.get('source') or 'N/A'}"
                        )

                        source_url = source.get("source_url")

                        if source_url:
                            st.markdown(
                                f"[Open source]({source_url})"
                            )

                        st.divider()

            model = message.get("model")
            provider = message.get("provider")

            if model or provider:

                st.caption(
                    f"Model: {model or 'N/A'} | "
                    f"Embedding provider: {provider or 'N/A'}"
                )


# -------------------------------
# Chat Input
# -------------------------------

prompt = st.chat_input(
    "Ask your question about MVGR College..."
)

if st.session_state.pending_question:

    prompt = st.session_state.pending_question
    st.session_state.pending_question = None


# -------------------------------
# Process User Query
# -------------------------------

if prompt:

    # Save user message
    messages.append({
        "role": "user",
        "content": prompt,
    })

    # Automatically generate conversation title
    if active_chat["title"] == "New conversation":
        active_chat["title"] = prompt[:35]

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner("Searching college information..."):

            try:

                response = requests.post(
                    API_URL,
                    json={"query": prompt},
                    timeout=60,
                )

                response.raise_for_status()

                result = response.json()

                answer = result.get(
                    "answer",
                    "I couldn't generate an answer."
                )

                sources = result.get("sources", [])

                model = result.get("model")
                provider = result.get("provider")

                st.markdown(answer)

                if sources:

                    with st.expander("📚 View sources"):

                        for source in sources:

                            st.markdown(
                                f"**Source {source.get('source_number')}**"
                            )

                            st.write(
                                f"FAQ ID: {source.get('faq_id') or 'N/A'}"
                            )

                            st.write(
                                f"Document: {source.get('source') or 'N/A'}"
                            )

                            if source.get("source_url"):
                                st.markdown(
                                    f"[Open source]({source['source_url']})"
                                )

                            st.divider()

                if model or provider:

                    st.caption(
                        f"Model: {model or 'N/A'} | "
                        f"Embedding provider: {provider or 'N/A'}"
                    )

                # Save assistant response
                messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                    "model": model,
                    "provider": provider,
                })

            except requests.exceptions.ConnectionError:

                error_message = (
                    "Unable to connect to the backend. "
                    "Please make sure FastAPI is running."
                )

                st.error(error_message)

                messages.append({
                    "role": "assistant",
                    "content": error_message,
                })

            except requests.exceptions.Timeout:

                error_message = (
                    "The request timed out. Please try again."
                )

                st.error(error_message)

                messages.append({
                    "role": "assistant",
                    "content": error_message,
                })

            except requests.exceptions.HTTPError as error:

                error_message = (
                    f"Backend returned an error: {error}"
                )

                st.error(error_message)

                messages.append({
                    "role": "assistant",
                    "content": error_message,
                })

            except Exception as error:

                error_message = f"Unexpected error: {error}"

                st.error(error_message)

                messages.append({
                    "role": "assistant",
                    "content": error_message,
                })
