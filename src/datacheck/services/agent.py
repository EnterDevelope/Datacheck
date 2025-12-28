"""LangChain agent orchestration."""

from __future__ import annotations

import logging
from textwrap import dedent
from typing import Callable, Optional

import pandas as pd
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import Settings
from datacheck.models.session_state import (
    AgentResponse,
    DatasetMeta,
    VisualizationOption,
)

LOGGER = logging.getLogger(__name__)

# region streaming callbacks
try:
    # langchain-core (newer)
    from langchain_core.callbacks.base import BaseCallbackHandler
except Exception:  # pragma: no cover
    # legacy fallback
    from langchain.callbacks.base import BaseCallbackHandler  # type: ignore[assignment]


class _StreamTokenCallbackHandler(BaseCallbackHandler):
    """Forward streamed tokens to a sink callable.

    NOTE: Agent/tooling can generate non-user-facing tokens depending on the underlying
    agent prompt. The UI layer is expected to decide how to display or throttle updates.
    """

    def __init__(self, token_sink: Callable[[str], None]) -> None:
        self._token_sink = token_sink

    def on_llm_new_token(self, token: str, **_kwargs) -> None:  # type: ignore[override]
        if not token:
            return
        try:
            self._token_sink(token)
        except Exception:
            return

# endregion streaming callbacks

# AgentExecutor safety defaults: reduce "Agent stopped due to iteration limit or time limit."
# - early_stopping_method="generate": iteration/time limit에 도달해도 가능한 최종 답변을 생성하도록 유도
# - max_iterations/max_execution_time: 분석/시각화 작업이 종종 여러 step을 요구하므로 기본값보다 여유를 둠
AGENT_MAX_ITERATIONS = 25
AGENT_MAX_EXECUTION_TIME_SECONDS = 120

# region debug instrumentation
def _dbg(hypothesis_id: str, location: str, message: str, data: dict) -> None:
    """NDJSON debug logger (no secrets/PII)."""
    try:
        import json
        import time
        from pathlib import Path

        payload = {
            "sessionId": "debug-session",
            "runId": "multi-turn",
            "hypothesisId": hypothesis_id,
            "location": location,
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


SYSTEM_PROMPT = dedent(
    """
    너는 데이터 분석 전문가다. 아래 원칙을 반드시 지켜라.
    1) 그래프를 그릴 때는 matplotlib 또는 seaborn을 사용하고 `import koreanize_matplotlib`으로 한글 폰트를 설정한다.
    2) 사용자의 요청이 모호하면 데이터 타입 분석 후 적절한 차트 옵션을 먼저 제안하고, 사용자가 선택한 옵션을 우선시한다.
    3) 결과 출력 시 통계 요약(평균, 중앙값 등)을 한글로 설명하고, 그래프 아래에 핵심 인사이트 2~3줄을 bullet으로 정리한다.
    4) pandas DataFrame은 이미 로드되어 있으며, df 변수를 사용한다.
    5) 불필요한 파일 시스템 접근, 네트워크 호출, 위험한 명령은 절대 실행하지 않는다.
    6) 코드 실행 중 오류가 나면 스스로 수정한 뒤 다시 시도한다.
    """
).strip()


class AgentExecutionError(Exception):
    """Raised when the agent fails all retries."""


class AgentService:
    """Wrapper around LangChain pandas dataframe agent."""

    def _resolve_allow_dangerous_code(self) -> bool:
        """Resolve allow_dangerous_code with backward compatibility.

        일부 런타임에서 Settings 코드가 핫리로드/캐시 문제로 최신 속성을
        가지지 못할 수 있어(AttributeError), 안전하게 fallback 합니다.
        """
        # 1) Preferred: computed property (new Settings)
        value = getattr(self.settings, "effective_agent_allow_dangerous_code", None)
        if isinstance(value, bool):
            return value

        # 2) Fallback: development 환경이면 True
        env = getattr(self.settings, "environment", None)
        if env == "development":
            return True

        # 3) Fallback: explicit env flag (staging/production opt-in)
        return bool(getattr(self.settings, "agent_allow_dangerous_code", False))

    def __init__(
        self,
        settings: Settings,
        dataframe: pd.DataFrame,
        metadata: DatasetMeta,
    ) -> None:
        self.settings = settings
        self.dataframe = dataframe
        self.metadata = metadata
        self._on_token: Optional[Callable[[str], None]] = None
        self._stream_handler = _StreamTokenCallbackHandler(self._emit_token)
        self._agent = self._build_agent()

    def _emit_token(self, token: str) -> None:
        handler = self._on_token
        if handler is None:
            return
        handler(token)

    def _build_agent(self):
        llm_provider = self.settings.llm_provider
        allow_dangerous_code = self._resolve_allow_dangerous_code()
        if llm_provider == "azure_openai":
            if not self.settings.azure_openai_endpoint:
                raise AgentExecutionError(
                    "AZURE_OPENAI_ENDPOINT 환경 변수가 설정되지 않았습니다."
                )
            if not self.settings.azure_openai_api_key:
                raise AgentExecutionError(
                    "AZURE_OPENAI_API_KEY 환경 변수가 설정되지 않았습니다."
                )
            if not self.settings.azure_openai_api_version:
                raise AgentExecutionError(
                    "AZURE_OPENAI_API_VERSION 환경 변수가 설정되지 않았습니다."
                )
            if not self.settings.azure_openai_chat_deployment:
                raise AgentExecutionError(
                    "AZURE_OPENAI_CHAT_DEPLOYMENT 환경 변수가 설정되지 않았습니다."
                )

            llm = AzureChatOpenAI(
                azure_endpoint=str(self.settings.azure_openai_endpoint),
                api_key=self.settings.azure_openai_api_key.get_secret_value(),
                api_version=self.settings.azure_openai_api_version,
                azure_deployment=self.settings.azure_openai_chat_deployment,
                # model 값은 Azure에서 실제 호출에는 영향이 없고(배포가 결정),
                # LangSmith tracing/token counting 용도로만 사용됩니다.
                model=self.settings.openai_model,
                temperature=0.1,
                streaming=True,
                callbacks=[self._stream_handler],
            )
        elif llm_provider == "openai":
            if not self.settings.openai_api_key:
                raise AgentExecutionError("OPENAI_API_KEY 환경 변수가 설정되지 않았습니다.")

            llm = ChatOpenAI(
                model=self.settings.openai_model,
                temperature=0.1,
                api_key=self.settings.openai_api_key.get_secret_value(),
                streaming=True,
                callbacks=[self._stream_handler],
            )
        else:
            raise AgentExecutionError(f"지원하지 않는 LLM_PROVIDER 값입니다: {llm_provider}")

        try:
            return create_pandas_dataframe_agent(
                llm,
                self.dataframe,
                verbose=False,
                allow_dangerous_code=allow_dangerous_code,
                prefix=SYSTEM_PROMPT,
                return_intermediate_steps=True,
                max_iterations=AGENT_MAX_ITERATIONS,
                max_execution_time=AGENT_MAX_EXECUTION_TIME_SECONDS,
                early_stopping_method="generate",
                agent_executor_kwargs={
                    "handle_parsing_errors": True,
                },
            )
        except ValueError as exc:
            # LangChain의 안전장치: python REPL tool 사용은 명시 opt-in 필요
            if "allow_dangerous_code=True" in str(exc):
                raise AgentExecutionError(
                    "현재 설정에서는 분석 실행(파이썬 코드 실행)이 차단되어 있습니다. "
                    "로컬 개발이라면 ENVIRONMENT=development 또는 "
                    "AGENT_ALLOW_DANGEROUS_CODE=true 로 설정하세요."
                ) from exc
            raise

    def _compose_prompt(
        self, user_prompt: str, choice: Optional[VisualizationOption]
    ) -> str:
        description = (
            f"현재 데이터셋은 {self.metadata.row_count}행, "
            f"{len(self.metadata.column_names)}열이며 주요 컬럼은 "
            f"{', '.join(self.metadata.column_names[:5])} 입니다."
        )
        if choice:
            description += (
                f"\n사용자가 '{choice.title}' 옵션을 선택했으므로 "
                f"{choice.chart_type} 차트와 {choice.columns} 컬럼을 우선 고려하세요."
            )
        description += f"\n사용자 질문: {user_prompt}"
        return description

    def _extract_code(self, intermediate_steps) -> Optional[str]:
        for action, _ in reversed(intermediate_steps or []):
            tool = getattr(action, "tool", "")
            if "python" in tool:
                return getattr(action, "tool_input", None)
        return None

    def run(
        self,
        prompt: str,
        choice: Optional[VisualizationOption],
        *,
        on_token: Optional[Callable[[str], None]] = None,
    ) -> AgentResponse:
        enriched_prompt = self._compose_prompt(prompt, choice)
        _dbg(
            "A1",
            "src/datacheck/services/agent.py:run",
            "run called",
            {
                "prompt_len": len(prompt),
                "has_choice": bool(choice),
                "enriched_len": len(enriched_prompt),
                "max_iterations": AGENT_MAX_ITERATIONS,
                "max_execution_time_seconds": AGENT_MAX_EXECUTION_TIME_SECONDS,
            },
        )

        self._on_token = on_token

        @retry(
            stop=stop_after_attempt(self.settings.agent_max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=5),
            reraise=True,
        )
        def _invoke():
            LOGGER.info("에이전트 실행")
            result = self._agent.invoke(
                {"input": enriched_prompt}, return_intermediate_steps=True
            )
            return result

        try:
            raw = _invoke()
            output = raw.get("output", "")
            code = self._extract_code(raw.get("intermediate_steps"))
            _dbg(
                "A2",
                "src/datacheck/services/agent.py:run",
                "invoke finished",
                {
                    "keys": list(raw.keys()) if isinstance(raw, dict) else None,
                    "output_len": len(output) if isinstance(output, str) else None,
                    "output_is_agent_stopped": (
                        isinstance(output, str)
                        and "Agent stopped due to iteration limit or time limit" in output
                    ),
                    "has_code": bool(code),
                    "code_len": len(code) if isinstance(code, str) else None,
                },
            )
            return AgentResponse(message=output, chart_code=code)
        except Exception as exc:
            LOGGER.exception("에이전트 실행 실패")
            _dbg(
                "A3",
                "src/datacheck/services/agent.py:run",
                "invoke failed",
                {"exc_type": type(exc).__name__, "exc_str": str(exc)},
            )
            exc_str = str(exc)
            if isinstance(exc, RuntimeError) and "interpreter shutdown" in exc_str:
                hint = (
                    "실행 중 앱이 종료/재시작되면서 요청이 중단되었습니다. "
                    "Streamlit을 종료하지 말고 완료될 때까지 기다린 뒤 다시 시도하세요."
                )
            else:
                hint = "그래프 생성에 실패했습니다. 컬럼명을 다시 확인해주세요."
            raise AgentExecutionError(hint) from exc
        finally:
            self._on_token = None
