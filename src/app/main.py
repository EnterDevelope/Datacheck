"""Streamlit entrypoint for the Data Analyst Agent."""

from __future__ import annotations

import sys
from pathlib import Path
import json
import time

# Streamlit이 `src/app/main.py`로 실행될 때 프로젝트 루트가 `sys.path`에 없을 수 있어
# `config/` 같은 루트 패키지를 못 찾는 문제가 발생할 수 있습니다.
_project_root = Path(__file__).resolve().parents[2]
_project_root_str = str(_project_root)
_src_root_str = str(_project_root / "src")

# 로컬 소스(`src/`)를 최우선으로 두어 venv/site-packages에 설치된 동일 패키지보다
# 항상 현재 워크스페이스 코드를 사용하도록 보장합니다.
for p in (_src_root_str, _project_root_str):
    if p not in sys.path:
        sys.path.insert(0, p)

from dataclasses import asdict
from typing import Callable, Optional

import streamlit as st

from app.components.chat import (
    append_agent_message,
    append_user_message,
    render_history,
)
from app.components.loading import render_streaming_assistant_bubble
from app.components.input_area import (
    render_input_area,
    render_visual_suggestions,
)
from app.components.sidebar import render_sidebar
from app.styles import inject_design_tokens
from config.settings import Settings, get_settings
from datacheck.models.session_state import (
    AgentResponse,
    SessionStore,
    VisualizationOption,
)
import importlib
import datacheck.services.agent as agent_mod
from datacheck.services.auth import AuthError, AuthService, DomainNotAllowedError
import datacheck.services.visualization as viz_mod
from datacheck.utils.env_loader import load_env_file
from datacheck.utils.logger import configure_logging


def _dbg(hypothesis_id: str, location: str, message: str, data: dict) -> None:
    """NDJSON debug logger (no secrets/PII)."""
    try:
        payload = {
            "sessionId": "debug-session",
            "runId": "multi-turn",
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data,
            "timestamp": int(time.time() * 1000),
        }
        log_path = Path(__file__).resolve().parents[2] / ".cursor" / "debug.log"
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _df_profile_for_debug(df) -> dict:
    """Lightweight dtype profile for debug logs (no data values)."""
    try:
        import pandas as pd
        from pandas.api.types import is_numeric_dtype

        if not isinstance(df, pd.DataFrame):
            return {"is_dataframe": False}
        dtypes = {c: str(df[c].dtype) for c in df.columns[:10]}
        numeric_cols = [c for c in df.columns if is_numeric_dtype(df[c])]
        return {
            "is_dataframe": True,
            "col_count": len(df.columns),
            "numeric_count": len(numeric_cols),
            "numeric_sample": numeric_cols[:5],
            "dtype_sample": dtypes,
        }
    except Exception as exc:
        return {"profile_error": f"{type(exc).__name__}: {exc}"}


def _ensure_sessionstore_generation_api() -> None:
    """Ensure SessionStore has generation/streaming/cache APIs at runtime.

    Streamlit can keep older modules/classes in sys.modules across reruns. If an older
    SessionStore class is imported, calling newly added methods can crash the app.
    Patch missing methods onto the class to keep the UI resilient.
    """
    import time as _time

    def _state(self):
        raw = getattr(self, "_state", None)
        # Streamlit's session_state proxy does not always subclass MutableMapping.
        # Use duck-typing so we can still write into the real session state.
        if raw is not None and hasattr(raw, "__setitem__") and hasattr(raw, "get"):
            return raw
        return {}

    if not hasattr(SessionStore, "is_generating"):

        def is_generating(self) -> bool:  # type: ignore[no-redef]
            return bool(_state(self).get("is_generating", False))

        setattr(SessionStore, "is_generating", is_generating)

    if not hasattr(SessionStore, "start_generation"):

        def start_generation(self, prompt: str) -> None:  # type: ignore[no-redef]
            s = _state(self)
            s["is_generating"] = True
            s["generating_prompt"] = prompt
            s["stream_buffer"] = ""
            s["stream_started_at_ms"] = int(_time.time() * 1000)

        setattr(SessionStore, "start_generation", start_generation)

    if not hasattr(SessionStore, "append_stream_delta"):

        def append_stream_delta(self, text: str) -> None:  # type: ignore[no-redef]
            if not text:
                return
            s = _state(self)
            current = s.get("stream_buffer", "")
            if not isinstance(current, str):
                current = str(current)
            s["stream_buffer"] = current + text

        setattr(SessionStore, "append_stream_delta", append_stream_delta)

    if not hasattr(SessionStore, "finish_generation"):

        def finish_generation(self) -> None:  # type: ignore[no-redef]
            s = _state(self)
            s["is_generating"] = False
            s.pop("generating_prompt", None)
            s["stream_buffer"] = ""
            s.pop("stream_started_at_ms", None)

        setattr(SessionStore, "finish_generation", finish_generation)

    if not hasattr(SessionStore, "get_generating_prompt"):

        def get_generating_prompt(self) -> Optional[str]:  # type: ignore[no-redef]
            value = _state(self).get("generating_prompt")
            if not value:
                return None
            return str(value)

        setattr(SessionStore, "get_generating_prompt", get_generating_prompt)

    if not hasattr(SessionStore, "get_stream_buffer"):

        def get_stream_buffer(self) -> str:  # type: ignore[no-redef]
            value = _state(self).get("stream_buffer", "")
            return value if isinstance(value, str) else str(value)

        setattr(SessionStore, "get_stream_buffer", get_stream_buffer)

    if not hasattr(SessionStore, "get_stream_started_at_ms"):

        def get_stream_started_at_ms(self) -> Optional[int]:  # type: ignore[no-redef]
            value = _state(self).get("stream_started_at_ms")
            if value is None:
                return None
            try:
                return int(value)
            except Exception:
                return None

        setattr(SessionStore, "get_stream_started_at_ms", get_stream_started_at_ms)

    if not hasattr(SessionStore, "get_dataframe_hash"):

        def get_dataframe_hash(self) -> Optional[str]:  # type: ignore[no-redef]
            value = _state(self).get("dataframe_hash")
            if not value:
                return None
            return str(value)

        setattr(SessionStore, "get_dataframe_hash", get_dataframe_hash)

    if not hasattr(SessionStore, "set_cached_agent"):

        def set_cached_agent(self, agent, dataframe_hash: str) -> None:  # type: ignore[no-redef]
            s = _state(self)
            s["cached_agent"] = agent
            s["cached_agent_dataframe_hash"] = dataframe_hash

        setattr(SessionStore, "set_cached_agent", set_cached_agent)

    if not hasattr(SessionStore, "get_cached_agent"):

        def get_cached_agent(self):  # type: ignore[no-redef]
            return _state(self).get("cached_agent")

        setattr(SessionStore, "get_cached_agent", get_cached_agent)

    if not hasattr(SessionStore, "get_cached_agent_dataframe_hash"):

        def get_cached_agent_dataframe_hash(self) -> Optional[str]:  # type: ignore[no-redef]
            value = _state(self).get("cached_agent_dataframe_hash")
            if not value:
                return None
            return str(value)

        setattr(SessionStore, "get_cached_agent_dataframe_hash", get_cached_agent_dataframe_hash)

    if not hasattr(SessionStore, "clear_cached_agent"):

        def clear_cached_agent(self) -> None:  # type: ignore[no-redef]
            s = _state(self)
            s.pop("cached_agent", None)
            s.pop("cached_agent_dataframe_hash", None)

        setattr(SessionStore, "clear_cached_agent", clear_cached_agent)


def _ensure_auth(session: SessionStore, auth_service: AuthService) -> None:
    user = session.get_user()
    if user:
        return

    params = st.query_params

    def _first(value):
        if value is None:
            return None
        if isinstance(value, list):
            return value[0] if value else None
        return value

    code = _first(params.get("code"))
    state = _first(params.get("state"))
    expected_state = session.get_oauth_state()

    # Streamlit 세션이 리다이렉트 사이에 바뀔 수 있으므로(expected_state 유실 가능),
    # state 검증은 AuthService 내부(HMAC 서명)에서 stateless하게 수행합니다.
    if code and state:
        try:
            user = auth_service.fetch_user(code, state)
            session.set_user(user)
            session.pop_oauth_state()
            session.clear_login_url()
            st.query_params.clear()
            if hasattr(st, "rerun"):
                st.rerun()
            else:
                st.experimental_rerun()
        except DomainNotAllowedError as exc:
            st.error(str(exc))
            st.stop()
        except AuthError as exc:
            st.error(f"인증에 실패했습니다: {exc}")
            st.stop()

    login_url = session.get_login_url()
    if not login_url:
        request = auth_service.create_login_request()
        session.set_oauth_state(request.state)
        session.set_login_url(request.url)
        login_url = request.url

    st.title("Data Analyst Agent")
    st.caption("Google 계정으로 로그인하세요.")
    st.link_button("Google 로그인", login_url, use_container_width=True)
    st.stop()


def _execute_agent(
    session: SessionStore,
    settings: Settings,
    prompt: str,
    choice: Optional[VisualizationOption],
    *,
    on_token: Optional[Callable[[str], None]] = None,
) -> None:
    _dbg(
        "M3",
        "src/app/main.py:_execute_agent",
        "enter",
        {"prompt_len": len(prompt), "has_choice": bool(choice)},
    )
    # NOTE: agent_mod를 함수 내부에서 재할당하면 Python이 로컬 변수로 판단하여
    # UnboundLocalError가 발생할 수 있습니다. 로컬 변수(mod)로만 다룹니다.
    mod = agent_mod
    try:
        df = session.get_dataframe()
        meta = session.get_dataset_meta()
        if df is None or meta is None:
            st.error("데이터프레임이 초기화되지 않았습니다.")
            return
        _dbg(
            "M7",
            "src/app/main.py:_execute_agent",
            "df profile before agent",
            _df_profile_for_debug(df),
        )

        try:
            # Streamlit은 모듈 캐시가 남아 코드 변경이 즉시 반영되지 않을 수 있어
            # 실행 시점에 강제 reload 하여 최신 코드를 사용합니다(개발 환경).
            # (production에서는 일반적으로 hot reload를 사용하지 않습니다.)
            if getattr(settings, "environment", None) == "development":
                mod = importlib.reload(mod)
        except Exception:
            pass

        dataframe_hash = session.get_dataframe_hash()
        cached_agent = session.get_cached_agent()
        cached_hash = session.get_cached_agent_dataframe_hash()
        use_cache = (
            getattr(settings, "environment", None) != "development"
            and bool(dataframe_hash)
            and cached_agent is not None
            and cached_hash == dataframe_hash
        )
        agent = cached_agent if use_cache else mod.AgentService(settings=settings, dataframe=df, metadata=meta)
        if not use_cache and dataframe_hash:
            session.set_cached_agent(agent, dataframe_hash)

        response = agent.run(prompt, choice, on_token=on_token)
        _dbg(
            "M4",
            "src/app/main.py:_execute_agent",
            "agent returned",
            {"message_len": len(response.message), "has_chart_code": bool(response.chart_code)},
        )
        append_agent_message(session, response)
        df_after = session.get_dataframe()
        _dbg(
            "M8",
            "src/app/main.py:_execute_agent",
            "df profile after agent",
            _df_profile_for_debug(df_after),
        )
    except mod.AgentExecutionError as exc:
        _dbg(
            "M5",
            "src/app/main.py:_execute_agent",
            "AgentExecutionError",
            {"exc_str": str(exc)},
        )
        append_agent_message(
            session,
            AgentResponse(
                message=str(exc),
                chart_title=None,
                chart_code=None,
                error_hint=str(exc),
            ),
        )
        st.error(str(exc))


def _render_visual_choice_flow(
    session: SessionStore,
    settings: Settings,
    pending_prompt: str,
    options: list[VisualizationOption],
) -> None:
    """Render visualization suggestions and execute agent when user selects."""
    st.warning("원하는 차트 옵션을 선택하세요.")
    selection = render_visual_suggestions(options)
    if selection:
        session.set_visual_choice(selection)
        session.clear_pending_context()
        # NOTE: Streamlit SessionStateProxy can behave unexpectedly with certain wrappers.
        # Use st.session_state as the source of truth for generation flags to guarantee writes.
        try:
            st.session_state["is_generating"] = True
            st.session_state["generating_prompt"] = pending_prompt
            st.session_state["stream_buffer"] = ""
            st.session_state["stream_started_at_ms"] = int(time.time() * 1000)
        except Exception:
            # Fall back to SessionStore API if direct session_state writes fail.
            session.start_generation(pending_prompt)
        if hasattr(st, "rerun"):
            st.rerun()
        else:
            st.experimental_rerun()


def main() -> None:
    st.set_page_config(
        page_title="Data Analyst Agent",
        layout="wide",
    )
    load_env_file()
    configure_logging()
    inject_design_tokens()

    try:
        settings = get_settings()
    except Exception as exc:
        st.error(
            "환경변수 설정이 누락되어 앱이 시작되지 않았습니다. "
            "GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET 값을 확인하세요."
        )
        st.stop()

    _ensure_sessionstore_generation_api()
    session = SessionStore(st.session_state)
    auth_service = AuthService(settings)
    _ensure_auth(session, auth_service)

    render_sidebar(settings, session)

    st.header("분석 대화")
    render_history(session)

    dataframe = session.get_dataframe()
    if dataframe is None:
        st.info("CSV 파일을 업로드하면 분석을 시작할 수 있습니다.")
        return

    raw_is_generating = bool(st.session_state.get("is_generating", False))

    # Generating flow: show streaming bubble immediately, then run the agent.
    if raw_is_generating:
        prompt = st.session_state.get("generating_prompt")
        started_at_ms = st.session_state.get("stream_started_at_ms")
        stream_placeholder = st.empty()
        should_execute = True

        def _elapsed_s() -> Optional[float]:
            if started_at_ms is None:
                return None
            try:
                return max(0.0, (time.time() * 1000 - int(started_at_ms)) / 1000)
            except Exception:
                return None

        def _render_streaming(text: str, *, loading: bool) -> None:
            stream_placeholder.markdown(
                render_streaming_assistant_bubble(
                    text,
                    loading=loading,
                    elapsed_s=_elapsed_s(),
                ),
                unsafe_allow_html=True,
            )

        # Initial placeholder render so the user sees immediate feedback.
        _render_streaming(str(st.session_state.get("stream_buffer", "")), loading=True)

        try:
            if not prompt:
                append_agent_message(
                    session,
                    AgentResponse(
                        message="요청이 유실되었습니다. 다시 시도해주세요.",
                        chart_title=None,
                        chart_code=None,
                        error_hint="세션 상태에 prompt가 없습니다.",
                    ),
                )
                should_execute = False

            if should_execute:
                selected_choice = session.get_visual_choice()

                def _on_token(delta: str) -> None:
                    # Keep buffer in st.session_state to remain consistent with the gate.
                    current = str(st.session_state.get("stream_buffer", ""))
                    st.session_state["stream_buffer"] = current + (delta or "")
                    _render_streaming(str(st.session_state.get("stream_buffer", "")), loading=True)

                _execute_agent(session, settings, prompt, selected_choice, on_token=_on_token)
        finally:
            # Clear generation state using st.session_state as source of truth.
            try:
                st.session_state["is_generating"] = False
                st.session_state.pop("generating_prompt", None)
                st.session_state["stream_buffer"] = ""
                st.session_state.pop("stream_started_at_ms", None)
            except Exception:
                session.finish_generation()

        if hasattr(st, "rerun"):
            st.rerun()
        else:
            st.experimental_rerun()

    pending_options_raw = session.get_pending_options()
    pending_prompt = session.get_pending_prompt()
    selected_choice = session.get_visual_choice()
    _dbg(
        "M1",
        "src/app/main.py:main",
        "pre-branch state",
        {
            "has_pending_options": bool(pending_options_raw),
            "pending_option_count": len(pending_options_raw) if pending_options_raw else 0,
            "has_pending_prompt": bool(pending_prompt),
            "pending_prompt_len": len(pending_prompt) if pending_prompt else 0,
            "has_visual_choice": bool(selected_choice),
            "history_len": len(session.get_history()),
        },
    )

    # 비정상 상태 방어: pending_prompt만 남고 옵션이 없는 경우(이전 런에서 중단/예외 등)
    if pending_prompt and not pending_options_raw:
        session.clear_pending_context()
        pending_prompt = None

    if pending_options_raw and pending_prompt:
        options = [VisualizationOption(**item) for item in pending_options_raw]
        _render_visual_choice_flow(session, settings, pending_prompt, options)
        return

    user_prompt, submitted = render_input_area(disabled=session.is_generating())
    _dbg(
        "M2",
        "src/app/main.py:main",
        "input_area returned",
        {"submitted": bool(submitted), "prompt_len": len(user_prompt) if user_prompt else 0},
    )
    if submitted and user_prompt:
        append_user_message(session, user_prompt)
        # 개발 환경에서 모듈 캐시로 인해 최신 로직이 반영되지 않는 경우가 있어 reload 합니다.
        if getattr(settings, "environment", None) == "development":
            try:
                importlib.reload(viz_mod)
            except Exception:
                pass
        intent = viz_mod.detect_intent(user_prompt)
        _dbg(
            "M2",
            "src/app/main.py:main",
            "intent detected",
            {"intent": str(intent)},
        )
        if intent == viz_mod.VisualizationIntent.AMBIGUOUS:
            _dbg(
                "M9",
                "src/app/main.py:main",
                "df profile before suggest_visualizations",
                _df_profile_for_debug(dataframe),
            )
            options = viz_mod.suggest_visualizations(dataframe)
            _dbg(
                "M6",
                "src/app/main.py:main",
                "suggest_visualizations returned",
                {"option_count": len(options) if options is not None else None},
            )
            session.set_pending_prompt(user_prompt)
            session.set_pending_options([asdict(option) for option in options])
            # 같은 런에서 바로 추천 UI를 보여 "아무 변화 없음"처럼 느껴지지 않게 함
            _render_visual_choice_flow(session, settings, user_prompt, options)
            return
        else:
            session.clear_pending_context()
            if hasattr(st, "rerun"):
                try:
                    st.session_state["is_generating"] = True
                    st.session_state["generating_prompt"] = user_prompt
                    st.session_state["stream_buffer"] = ""
                    st.session_state["stream_started_at_ms"] = int(time.time() * 1000)
                except Exception:
                    session.start_generation(user_prompt)
                st.rerun()
            else:
                try:
                    st.session_state["is_generating"] = True
                    st.session_state["generating_prompt"] = user_prompt
                    st.session_state["stream_buffer"] = ""
                    st.session_state["stream_started_at_ms"] = int(time.time() * 1000)
                except Exception:
                    session.start_generation(user_prompt)
                st.experimental_rerun()


if __name__ == "__main__":
    main()

