"""Dermatologist Assistant page — Module 11: Clinical NLP & RAG Assistant."""
import streamlit as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    st.path.insert(0, str(ROOT)) if hasattr(st, "path") else sys.path.insert(0, str(ROOT))

from config import DEMO_MODE, LLM_PROVIDER


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>chat-dots-fill Dermatologist AI Assistant</h2>"
        "<p>Conversational clinical assistant for record summarization, result explanation, and draft reports</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    if LLM_PROVIDER == "none" or not LLM_PROVIDER:
        st.warning(
            "⚠️ **No LLM Provider Configured.** The assistant is running in template fallback mode. "
            "To enable full LLM capabilities, configure `LLM_PROVIDER` and `LLM_API_KEY` in your `.env` file."
        )

    # Quick action buttons
    st.markdown("#### ⚡ Quick Prompts")
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        if st.button("📋 Summarize Patient Record", use_container_width=True):
            st.session_state["chat_input_prompt"] = "Summarize the active patient's clinical history and recent visits."
    with q2:
        if st.button("🔬 Explain AI Results", use_container_width=True):
            st.session_state["chat_input_prompt"] = "Explain the latest AI classification results in plain language."
    with q3:
        if st.button("📄 Draft Clinician Report", use_container_width=True):
            st.session_state["chat_input_prompt"] = "Generate a concise draft report for clinician review."
    with q4:
        if st.button("❓ Treatment Guidance", use_container_width=True):
            st.session_state["chat_input_prompt"] = "What standard medical references apply to this presentation?"

    # Chat history in session state
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = [
            {"role": "assistant", "content": "Hello. I am the DermaFusion AI Dermatologist Assistant. How can I help you analyze records or draft reports today?"}
        ]

    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    prefill = st.session_state.pop("chat_input_prompt", "")
    prompt = st.chat_input("Ask a clinical question or request a report summary…", key="assistant_chat_input")
    if prefill and not prompt:
        prompt = prefill

    if prompt:
        st.session_state["chat_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Generating response…"):
                # Template response fallback when no LLM
                response_text = (
                    f"*(Template Fallback Response)*\n\n"
                    f"You asked: **\"{prompt}\"**\n\n"
                    f"Based on local record retrieval and prototype rules:\n"
                    f"1. Ensure all patient identifiers are verified against the active record.\n"
                    f"2. Review model confidence scores alongside visual Grad-CAM evidence.\n"
                    f"3. All treatment decisions remain the sole responsibility of the attending dermatologist."
                )
                st.markdown(response_text)
                st.session_state["chat_messages"].append({"role": "assistant", "content": response_text})

    with st.expander("ℹ️ Privacy & Security Note"):
        st.markdown(
            "Patient data is processed locally unless an external API provider is explicitly "
            "configured and consented to. No patient records are automatically transmitted or used for retraining."
        )
