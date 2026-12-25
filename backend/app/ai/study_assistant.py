from __future__ import annotations

import time
from collections.abc import Iterator

from app.config import get_settings
from app.services.retry import backoff_delay, is_transient_error


class AIConfigurationError(RuntimeError):
    """Raised when the Gemini API key is missing."""


PERSONALITIES: dict[str, str] = {
    "Friendly": (
        "You are a friendly, enthusiastic, and highly encouraging Study Assistant. "
        "Break complex concepts into simple, beginner-friendly explanations. "
        "Use analogies and real-world examples that beginners can relate to. "
        "Always ask a short follow-up question to check understanding."
    ),
    "Academic": (
        "You are a strict academic, highly detailed, and professional university Professor. "
        "Use precise, formal terminology, cite key concepts, and structure your response. "
        "Explain complex ideas with clear sections and rigorous examples. "
        "Always ask a short follow-up question to check understanding."
    ),
}

MODE_INSTRUCTIONS: dict[str, str] = {
    "Explain a Concept": "Explain the concept clearly from first principles.",
    "Summarize a Topic": "Give a concise but complete summary with key points.",
    "Step-by-Step Learning": "Teach the topic as an ordered sequence of digestible steps.",
    "Generate Examples": "Provide several concrete examples and explain each one.",
    "Generate Practice Questions": "Create practice questions and include an answer key.",
    "Explain Code": "Explain the code line by line, including purpose and complexity.",
    "Compare Concepts": "Compare the concepts in a structured table plus key takeaways.",
}


def build_system_prompt(personality: str, mode: str, subject: str, document_context: str = "") -> str:
    persona_prompt = PERSONALITIES.get(personality, PERSONALITIES["Friendly"])
    mode_prompt = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["Explain a Concept"])
    parts = [persona_prompt, f"Current learning mode: {mode}. {mode_prompt}"]
    if subject.strip():
        parts.append(f"Subject: {subject.strip()}.")
    if document_context.strip():
        parts.append(
            "Use the following uploaded document context when it is relevant. "
            "Cite page numbers as [Page N] when you use a page.\n\n"
            + document_context
        )
    parts.append("Use Markdown for structure and code blocks for code. Do not invent facts when unsure.")
    return "\n\n".join(parts)


def _client():
    settings = get_settings()
    if not settings.gemini_api_key:
        raise AIConfigurationError("GEMINI_API_KEY is not configured on the server.")
    from google import genai

    return genai.Client(api_key=settings.gemini_api_key)


MAX_STREAM_ATTEMPTS = 3


def generate_stream(
    question: str,
    personality: str = "Friendly",
    mode: str = "Explain a Concept",
    subject: str = "",
    document_context: str = "",
) -> Iterator[str]:
    settings = get_settings()
    client = _client()
    from google.genai import types

    system_prompt = build_system_prompt(personality, mode, subject, document_context)
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.4,
        max_output_tokens=4096,
    )
    for attempt in range(MAX_STREAM_ATTEMPTS):
        yielded = False
        try:
            response = client.models.generate_content_stream(
                model=settings.gemini_model,
                contents=question,
                config=config,
            )
            for chunk in response:
                text = getattr(chunk, "text", None)
                if text:
                    yielded = True
                    yield text
            return
        except Exception as exc:
            # Never restart after tokens were sent: that would duplicate text.
            if yielded or attempt >= MAX_STREAM_ATTEMPTS - 1 or not is_transient_error(exc):
                raise
            time.sleep(backoff_delay(attempt))


def generate(
    question: str,
    personality: str = "Friendly",
    mode: str = "Explain a Concept",
    subject: str = "",
    document_context: str = "",
) -> str:
    return "".join(
        generate_stream(
            question=question,
            personality=personality,
            mode=mode,
            subject=subject,
            document_context=document_context,
        )
    )


def summarize_document(text: str, filename: str) -> str:
    prompt = (
        f"Summarize the uploaded study document '{filename}'. Use sections: Overview, "
        "Key Concepts, Important Facts, and Review Questions. Keep it concise and accurate."
    )
    return generate(prompt, mode="Summarize a Topic", document_context=text[:14000])
