"""Loading / streaming UI components for chat."""

from __future__ import annotations

from html import escape
from typing import Optional


def render_typing_indicator(label: str = "응답 생성 중") -> str:
    """Return HTML for a donut spinner with an accessible label."""
    safe_label = escape(label)
    return (
        "<span class='typing-indicator' aria-label='"
        + safe_label
        + "'>"
        + "<span class='spinner-donut' aria-hidden='true'></span>"
        + "</span>"
    )


def render_streaming_assistant_bubble(
    text: str,
    *,
    loading: bool,
    elapsed_s: Optional[float] = None,
) -> str:
    """Return HTML bubble used while streaming assistant output.

    We intentionally render plain text (escaped) to avoid mixed markdown/HTML rendering issues
    during frequent updates.
    """
    safe_text = escape(text or "")
    indicator = render_typing_indicator() if loading else ""
    elapsed = ""
    if elapsed_s is not None and elapsed_s >= 0:
        elapsed = f"<div class='timestamp'>경과 {elapsed_s:.1f}s</div>"

    return (
        "<div class='chat-bubble-ai chat-bubble-ai-streaming'>"
        + elapsed
        + "<div class='streaming-row'>"
        + indicator
        + "<div class='streaming-text'>"
        + (safe_text if safe_text else " ")
        + "</div>"
        + "</div>"
        + "</div>"
    )


