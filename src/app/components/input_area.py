"""Sticky input area and helper controls."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Iterable, Optional

import streamlit as st

from datacheck.models.session_state import VisualizationOption


def _dbg(hypothesis_id: str, message: str, data: dict) -> None:
    """NDJSON debug logger (no secrets/PII)."""
    # region debug instrumentation
    try:
        payload = {
            "sessionId": "debug-session",
            "runId": "multi-turn",
            "hypothesisId": hypothesis_id,
            "location": "src/app/components/input_area.py:render_visual_suggestions",
            "message": message,
            "data": data,
            "timestamp": int(time.time() * 1000),
        }
        log_path = Path(__file__).resolve().parents[3] / ".cursor" / "debug.log"
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
    # endregion debug instrumentation


def render_input_area(*, disabled: bool = False) -> tuple[str, bool]:
    with st.form("chat-input", clear_on_submit=True):
        user_prompt = st.text_area(
            "질문 입력",
            placeholder="예) 사용자 등급별 세션 시간을 박스 플롯으로 보여줘",
            key="prompt_area",
            height=120,
            disabled=disabled,
        )
        submitted = st.form_submit_button("분석 요청", use_container_width=True, disabled=disabled)
    st.markdown("<div class='helper-text'>Ctrl + Enter 로 전송</div>", unsafe_allow_html=True)
    return user_prompt.strip(), submitted


def render_visual_suggestions(
    options: Iterable[VisualizationOption],
) -> Optional[VisualizationOption]:
    options = list(options)
    _dbg("UI10", "entered", {"option_count": len(options)})
    if not options:
        return None

    st.subheader("추천 차트")
    try:
        cols = st.columns(len(options))
    except Exception as exc:
        _dbg("UI11", "st.columns failed", {"exc_type": type(exc).__name__, "exc_str": str(exc)})
        st.error("추천 차트를 렌더링하는 중 오류가 발생했습니다.")
        return None
    for idx, option in enumerate(options):
        with cols[idx]:
            st.markdown(f"**{option.title}**")
            st.caption(option.description)
            if st.button("선택", key=f"viz_{idx}", use_container_width=True):
                _dbg("UI12", "selected", {"idx": idx, "title": option.title, "chart_type": option.chart_type})
                return option
    return None

