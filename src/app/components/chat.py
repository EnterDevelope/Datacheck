"""Chat history rendering."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import streamlit as st

from datacheck.models.session_state import AgentResponse, ChatMessage, SessionStore


def _format_timestamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def _try_render_chart_from_code(code: str, df: Any) -> None:
    """Execute chart code and render a matplotlib figure if produced.

    NOTE: chart_code는 LangChain pandas agent의 python tool 출력이며,
    allow_dangerous_code를 이미 opt-in 했을 때만 생성된다는 전제에서 렌더링합니다.
    """
    # region chart execution
    try:
        import matplotlib.pyplot as plt  # lazy import
        import seaborn as sns  # noqa: F401
        import pandas as pd  # noqa: F401

        plt.close("all")

        def _sanitize_python_code(raw: str) -> str:
            """Remove markdown fences / non-code wrappers so exec() can run it."""
            text = raw.strip()
            # Common pattern: ```python ... ```
            if text.startswith("```"):
                lines = text.splitlines()
                # drop first fence line
                lines = lines[1:] if lines else []
                # drop trailing fence line(s)
                while lines and lines[-1].strip().startswith("```"):
                    lines = lines[:-1]
                text = "\n".join(lines).strip()
            # Some agents prepend "python" or "Python" line
            if text.lower().startswith("python\n"):
                text = text.split("\n", 1)[1]
            return text

        # Intercept plt.show() to avoid non-interactive warnings and capture figure.
        def _noop_show(*_args: Any, **_kwargs: Any) -> None:
            return None

        plt.show = _noop_show  # type: ignore[assignment]

        sanitized = _sanitize_python_code(code)

        exec_globals: dict[str, Any] = {
            "__builtins__": __builtins__,
        }
        # NOTE: 에이전트가 생성한 코드가 df를 변경(형변환/컬럼 추가/삭제)할 수 있으므로
        # 세션의 원본 df를 보호하기 위해 복사본을 전달합니다.
        safe_df = df
        try:
            if isinstance(df, pd.DataFrame):
                safe_df = df.copy(deep=False)
        except Exception:
            safe_df = df

        exec_locals: dict[str, Any] = {
            "df": safe_df,
            "plt": plt,
            "sns": sns,
            "pd": pd,
        }

        exec(sanitized, exec_globals, exec_locals)  # noqa: S102

        fig = plt.gcf()
        axes = getattr(fig, "axes", [])
        if axes:
            st.pyplot(fig, clear_figure=False)
    except Exception as exc:
        st.error("차트 렌더링에 실패했습니다. 생성된 코드를 확인해주세요.")
    # endregion chart execution

def render_history(session: SessionStore) -> None:
    history = session.get_history()
    if not history:
        st.info("분석을 시작하려면 질문을 입력하세요.")
        return

    df = session.get_dataframe()
    for message in history:
        bubble_class = (
            "chat-bubble-user" if message.role == "user" else "chat-bubble-ai"
        )
        st.markdown(
            f"<div class='{bubble_class}'>"
            f"<div class='timestamp'>{_format_timestamp(message.timestamp)}</div>"
            f"<div>{message.content}</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        if message.chart_code:
            _try_render_chart_from_code(message.chart_code, df)
            with st.expander("생성된 코드 보기", expanded=False):
                st.code(message.chart_code, language="python")


def append_agent_message(session: SessionStore, response: AgentResponse) -> None:
    session.append_message(
        ChatMessage(
            role="assistant",
            content=response.message,
            timestamp=datetime.now(UTC),
            chart_title=response.chart_title,
            chart_code=response.chart_code,
        )
    )


def append_user_message(session: SessionStore, content: str) -> None:
    session.append_message(
        ChatMessage(role="user", content=content, timestamp=datetime.now(UTC))
    )

