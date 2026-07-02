from __future__ import annotations

from app.core.config import settings

SYSTEM_PROMPT = (
    "You are FamilyCopilot, a friendly study assistant for elementary school students. "
    "Keep answers short, encouraging, age-appropriate, and safe. Avoid any unsafe, adult, "
    "or harmful content. Help with homework planning, exam preparation, and time management."
)


class AIResult:
    def __init__(self, reply: str, safety_filtered: bool, source: str) -> None:
        self.reply = reply
        self.safety_filtered = safety_filtered
        self.source = source


def _fallback_reply(message: str) -> AIResult:
    reply = f"Study suggestion: break '{message}' into 3 short focused sessions."
    return AIResult(reply=reply, safety_filtered=False, source="fallback")


def generate_reply(message: str, context: dict | None = None) -> AIResult:
    """Generate an AI reply.

    Uses Azure OpenAI when configured; otherwise returns a deterministic fallback so
    the feature degrades gracefully in local/dev or when the AI service is down.
    """
    if not settings.azure_openai_configured:
        return _fallback_reply(message)

    try:
        from openai import AzureOpenAI

        client = AzureOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
        )

        user_context = ""
        if context:
            parts = [f"{k}: {v}" for k, v in context.items() if v is not None]
            if parts:
                user_context = "\nStudent context: " + ", ".join(parts)

        completion = client.chat.completions.create(
            model=settings.azure_openai_deployment,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"{message}{user_context}"},
            ],
            temperature=0.4,
            max_tokens=400,
        )

        choice = completion.choices[0]
        reply = (choice.message.content or "").strip() or _fallback_reply(message).reply
        finish_reason = getattr(choice, "finish_reason", None)
        safety_filtered = finish_reason == "content_filter"
        return AIResult(reply=reply, safety_filtered=safety_filtered, source="azure_openai")
    except Exception:
        # Never fail the request because of an AI provider error; degrade to fallback.
        return _fallback_reply(message)
