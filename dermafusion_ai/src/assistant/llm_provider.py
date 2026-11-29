"""LLM provider abstraction for Dermatologist Assistant."""
import logging

logger = logging.getLogger(__name__)


class LLMProvider:
    """Base LLM provider."""

    def generate(self, prompt: str, context: str = "") -> str:
        raise NotImplementedError


class TemplateLLMProvider(LLMProvider):
    """Template-based assistant fallback when no LLM API key is configured."""

    def generate(self, prompt: str, context: str = "") -> str:
        prompt_lower = prompt.lower()
        if "summary" in prompt_lower or "summarize" in prompt_lower:
            return (
                "**Patient Summary (Template Assistant)**\n\n"
                f"Context provided: {context[:200]}...\n\n"
                "• Patient records indicate regular follow-up history.\n"
                "• Lesion analysis shows consistent monitoring.\n"
                "• Recommendation: Continue prescribed dermatologist follow-up schedule."
            )
        elif "explain" in prompt_lower:
            return (
                "**Model Result Explanation (Template Assistant)**\n\n"
                "• The AI model evaluated the skin lesion image against trained dermatological categories.\n"
                "• Confidence scores reflect pattern similarity, not a definitive clinical diagnosis.\n"
                "• Always consult a board-certified dermatologist for physical examination and biopsy if necessary."
            )
        else:
            return (
                "**DermaFusion AI Dermatologist Assistant**\n\n"
                f"I received your query: '{prompt}'. As an AI research decision support tool, "
                "I recommend reviewing the patient's visual history, reported symptom timeline, and "
                "scheduling an in-person evaluation with a specialist."
            )
