"""Tamil Voice Assistant page — Module 5."""
import streamlit as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE, WHISPER_MODEL, TTS_ENGINE


_SYMPTOM_KEYWORDS = {
    "அரிப்பு": "itching", "வலி": "pain", "வீக்கம்": "swelling",
    "சிவப்பு": "redness", "சீழ்": "discharge", "புண்": "wound",
    "தடிப்பு": "rash", "எரிச்சல்": "burning", "ஒவ்வாமை": "allergy",
    "itching": "itching", "pain": "pain", "swelling": "swelling",
    "redness": "redness", "rash": "rash", "burning": "burning",
    "scaling": "scaling", "blister": "blisters",
}


def _extract_symptoms_from_text(text: str) -> dict:
    """Simple keyword extraction from transcribed text."""
    text_lower = text.lower()
    found = {}
    for kw, eng in _SYMPTOM_KEYWORDS.items():
        if kw in text_lower:
            found[eng] = True
    return found


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>🎙️ Tamil Voice Assistant</h2>"
        "<p>Record or upload Tamil/English audio for symptom extraction and voice feedback</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    if DEMO_MODE:
        st.info("ℹ️ DEMO MODE — Full voice functionality requires Whisper and TTS dependencies to be installed.")

    # Language selection
    language = st.radio("Language", ["Tamil", "English"], horizontal=True)
    lang_code = "ta" if language == "Tamil" else "en"

    # ── Audio upload ────────────────────────────────────────────────────
    st.subheader("📤 Upload Audio File")
    audio_file = st.file_uploader(
        "Upload WAV, MP3, or OGG audio",
        type=["wav", "mp3", "ogg", "m4a"],
        help="Record yourself describing your symptoms and upload the file here.",
    )

    # ── Browser recording notice ────────────────────────────────────────
    with st.expander("🎤 About In-Browser Recording"):
        st.markdown(
            """
            In-browser microphone recording in Streamlit requires the `streamlit-webrtc` or
            `audio-recorder-streamlit` package.

            **To enable recording:**
            ```
            pip install audio-recorder-streamlit
            ```
            Once installed and configured, a record button will appear here.

            **Alternative:** Record audio using your phone or computer's voice recorder,
            then upload the file above.
            """
        )
        try:
            from audio_recorder_streamlit import audio_recorder
            st.markdown("🟢 `audio-recorder-streamlit` detected — recording is available.")
            audio_bytes = audio_recorder(pause_threshold=3.0, sample_rate=16000)
            if audio_bytes:
                st.audio(audio_bytes, format="audio/wav")
                st.session_state["recorded_audio"] = audio_bytes
        except ImportError:
            st.warning("🔴 `audio-recorder-streamlit` not installed — in-browser recording unavailable.")

    transcript = st.session_state.get("voice_transcript", "")

    # ── Transcription ───────────────────────────────────────────────────
    col_trans, col_btn = st.columns([3, 1])
    with col_btn:
        transcribe_clicked = st.button("📝 Transcribe", use_container_width=True)

    if transcribe_clicked:
        if audio_file is None and "recorded_audio" not in st.session_state:
            st.error("Please upload or record an audio file before transcribing.")
        else:
            with st.spinner("Transcribing audio…"):
                try:
                    import whisper   # type: ignore
                    import tempfile, os

                    model = whisper.load_model(WHISPER_MODEL)
                    audio_bytes_data = (
                        audio_file.read() if audio_file else st.session_state["recorded_audio"]
                    )
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                        tmp.write(audio_bytes_data)
                        tmp_path = tmp.name

                    result = model.transcribe(tmp_path, language=lang_code)
                    os.unlink(tmp_path)
                    transcript = result.get("text", "")
                    st.session_state["voice_transcript"] = transcript
                    st.success("✅ Transcription complete.")
                except ImportError:
                    st.error(
                        "**Whisper not installed.** Install it with:\n"
                        "```\npip install openai-whisper\n```\n"
                        "You may also need `ffmpeg` installed on your system."
                    )
                    if DEMO_MODE:
                        demo_text = (
                            "அரிப்பு மற்றும் தடிப்பு இரண்டு வாரமாக உள்ளது. "
                            "வலியும் சிறிதளவு வீக்கமும் உள்ளது."
                            if lang_code == "ta"
                            else "I have had itching and rash for two weeks with some pain and swelling."
                        )
                        st.session_state["voice_transcript"] = demo_text
                        transcript = demo_text
                        st.info(f"⚠️ DEMO: Showing sample transcript — not from real audio.\n\n_{demo_text}_")
                except Exception as exc:
                    st.error(f"Transcription failed: {exc}")
                    st.warning("Ensure `ffmpeg` is installed and accessible on the system PATH.")

    # ── Editable transcript ─────────────────────────────────────────────
    st.subheader("📄 Transcript")
    transcript = st.text_area(
        "Edit the transcript if needed:",
        value=transcript,
        height=150,
        key="voice_transcript_area",
    )
    if transcript:
        st.session_state["voice_transcript"] = transcript

    # ── Symptom extraction ──────────────────────────────────────────────
    if transcript and transcript.strip():
        st.subheader("🔍 Extracted Symptoms")
        found_symptoms = _extract_symptoms_from_text(transcript)
        if found_symptoms:
            for k, _ in found_symptoms.items():
                st.markdown(f"- ✅ **{k.capitalize()}** detected")
            st.session_state["extracted_symptoms"] = found_symptoms
        else:
            st.info("No specific symptom keywords detected. The transcript can still be used as clinical notes.")

        if st.button("📋 Copy to Symptom Form", use_container_width=True):
            st.session_state["symptom_prefill"] = transcript
            st.success("Transcript saved. Go to **New Skin Analysis** to fill the symptom form.")

    # ── Text-to-speech output ───────────────────────────────────────────
    st.subheader("🔊 Text-to-Speech Output")
    tts_text = st.text_area(
        "Enter text to speak (diagnosis explanation, instructions, etc.)",
        placeholder="e.g. Your symptoms suggest eczema. Please consult a dermatologist.",
        height=100,
    )
    tts_col1, tts_col2 = st.columns(2)
    with tts_col1:
        speak_clicked = st.button("🔊 Speak", use_container_width=True)
    with tts_col2:
        tts_language = st.selectbox("TTS Language", ["Tamil", "English"], index=0 if lang_code == "ta" else 1)

    if speak_clicked and tts_text:
        tts_lang_code = "ta" if tts_language == "Tamil" else "en"
        with st.spinner("Generating speech…"):
            try:
                from gtts import gTTS   # type: ignore
                import io
                tts = gTTS(text=tts_text, lang=tts_lang_code)
                buf = io.BytesIO()
                tts.write_to_fp(buf)
                buf.seek(0)
                st.audio(buf, format="audio/mp3")
                st.success("✅ Speech generated.")
                st.download_button("⬇️ Download Audio", data=buf.getvalue(), file_name="dermafusion_tts.mp3")
            except ImportError:
                st.error(
                    "**gTTS not installed.** Install it with:\n"
                    "```\npip install gTTS\n```"
                )
            except Exception as exc:
                st.error(f"TTS failed: {exc}")

    # ── Setup instructions ──────────────────────────────────────────────
    with st.expander("ℹ️ Setup Instructions"):
        st.markdown(
            """
            ### Required Dependencies

            | Package | Purpose | Install |
            |---------|---------|---------|
            | `openai-whisper` | Speech-to-text | `pip install openai-whisper` |
            | `ffmpeg` | Audio processing | Download from https://ffmpeg.org |
            | `gTTS` | Text-to-speech | `pip install gTTS` |
            | `audio-recorder-streamlit` | Browser recording | `pip install audio-recorder-streamlit` |

            ### Whisper Model Sizes
            | Model | Size | Tamil Quality |
            |-------|------|---------------|
            | `tiny` | 75 MB | Basic |
            | `base` | 142 MB | Fair |
            | `small` | 466 MB | Good |
            | `medium` | 1.5 GB | Better |
            | `large` | 2.9 GB | Best |

            Set `WHISPER_MODEL=medium` in your `.env` file for better Tamil accuracy.
            """
        )
