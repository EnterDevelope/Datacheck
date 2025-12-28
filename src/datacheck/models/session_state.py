"""Session level models shared across the app."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, MutableMapping, Optional


class SessionKeys(str, Enum):
    USER = "user"
    DATAFRAME = "dataframe"
    DATASET_META = "dataset_meta"
    CHAT_HISTORY = "chat_history"
    VISUAL_CHOICE = "visual_choice"
    DATAFRAME_HASH = "dataframe_hash"
    OAUTH_STATE = "oauth_state"
    LOGIN_URL = "login_url"
    PENDING_PROMPT = "pending_prompt"
    PENDING_OPTIONS = "pending_options"
    # LLM generation / streaming UI
    IS_GENERATING = "is_generating"
    GENERATING_PROMPT = "generating_prompt"
    STREAM_BUFFER = "stream_buffer"
    STREAM_STARTED_AT_MS = "stream_started_at_ms"
    # Agent cache (avoid rebuilding on each prompt for same dataset)
    CACHED_AGENT = "cached_agent"
    CACHED_AGENT_DATAFRAME_HASH = "cached_agent_dataframe_hash"


@dataclass
class AuthenticatedUser:
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None

    @property
    def domain(self) -> str:
        return self.email.split("@")[-1]


@dataclass
class DatasetMeta:
    name: str
    row_count: int
    column_names: list[str]
    size_bytes: int
    sha256: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class VisualizationOption:
    chart_type: str
    title: str
    description: str
    columns: list[str]


@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: datetime
    chart_title: Optional[str] = None
    chart_code: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data


@dataclass
class AgentResponse:
    message: str
    chart_title: Optional[str] = None
    chart_code: Optional[str] = None
    error_hint: Optional[str] = None


class SessionStore:
    """Typed wrapper around Streamlit session_state."""

    def __init__(self, state: MutableMapping[str, Any]):
        self._state = state
        self._state.setdefault(SessionKeys.CHAT_HISTORY.value, [])
        self._state.setdefault(SessionKeys.IS_GENERATING.value, False)
        self._state.setdefault(SessionKeys.STREAM_BUFFER.value, "")

    def set_user(self, user: AuthenticatedUser) -> None:
        self._state[SessionKeys.USER.value] = asdict(user)

    def get_user(self) -> Optional[AuthenticatedUser]:
        payload = self._state.get(SessionKeys.USER.value)
        if not payload:
            return None
        return AuthenticatedUser(**payload)

    def set_dataframe(self, df: Any, sha256: str, meta: DatasetMeta) -> None:
        self._state[SessionKeys.DATAFRAME.value] = df
        self._state[SessionKeys.DATAFRAME_HASH.value] = sha256
        self._state[SessionKeys.DATASET_META.value] = asdict(meta)
        self.reset_chat_history()
        self.clear_pending_context()
        self.finish_generation()
        self.clear_cached_agent()

    def get_dataframe(self) -> Any:
        return self._state.get(SessionKeys.DATAFRAME.value)

    def get_dataframe_hash(self) -> Optional[str]:
        value = self._state.get(SessionKeys.DATAFRAME_HASH.value)
        if not value:
            return None
        return str(value)

    def get_dataset_meta(self) -> Optional[DatasetMeta]:
        payload = self._state.get(SessionKeys.DATASET_META.value)
        if not payload:
            return None
        return DatasetMeta(**payload)

    def append_message(self, message: ChatMessage) -> None:
        history: list[dict[str, Any]
                      ] = self._state[SessionKeys.CHAT_HISTORY.value]
        history.append(message.to_dict())
        self._state[SessionKeys.CHAT_HISTORY.value] = history

    def get_history(self) -> list[ChatMessage]:
        history: list[dict[str, Any]] = self._state.get(
            SessionKeys.CHAT_HISTORY.value, [])
        return [
            ChatMessage(
                role=item["role"],
                content=item["content"],
                timestamp=datetime.fromisoformat(item["timestamp"]),
                chart_title=item.get("chart_title"),
                chart_code=item.get("chart_code"),
            )
            for item in history
        ]

    def set_visual_choice(self, option: VisualizationOption) -> None:
        self._state[SessionKeys.VISUAL_CHOICE.value] = asdict(option)

    def get_visual_choice(self) -> Optional[VisualizationOption]:
        payload = self._state.get(SessionKeys.VISUAL_CHOICE.value)
        if not payload:
            return None
        return VisualizationOption(**payload)

    def set_oauth_state(self, value: str) -> None:
        self._state[SessionKeys.OAUTH_STATE.value] = value

    def get_oauth_state(self) -> Optional[str]:
        return self._state.get(SessionKeys.OAUTH_STATE.value)

    def pop_oauth_state(self) -> Optional[str]:
        return self._state.pop(SessionKeys.OAUTH_STATE.value, None)

    def set_login_url(self, url: str) -> None:
        self._state[SessionKeys.LOGIN_URL.value] = url

    def get_login_url(self) -> Optional[str]:
        return self._state.get(SessionKeys.LOGIN_URL.value)

    def clear_login_url(self) -> None:
        self._state.pop(SessionKeys.LOGIN_URL.value, None)

    def set_pending_prompt(self, prompt: str) -> None:
        self._state[SessionKeys.PENDING_PROMPT.value] = prompt

    def pop_pending_prompt(self) -> Optional[str]:
        return self._state.pop(SessionKeys.PENDING_PROMPT.value, None)

    def set_pending_options(self, options: list[dict[str, Any]]) -> None:
        self._state[SessionKeys.PENDING_OPTIONS.value] = options

    def pop_pending_options(self) -> Optional[list[dict[str, Any]]]:
        return self._state.pop(SessionKeys.PENDING_OPTIONS.value, None)

    def get_pending_options(self) -> Optional[list[dict[str, Any]]]:
        return self._state.get(SessionKeys.PENDING_OPTIONS.value)

    def get_pending_prompt(self) -> Optional[str]:
        return self._state.get(SessionKeys.PENDING_PROMPT.value)

    def clear_pending_context(self) -> None:
        self._state.pop(SessionKeys.PENDING_PROMPT.value, None)
        self._state.pop(SessionKeys.PENDING_OPTIONS.value, None)

    # region generation / streaming state
    def start_generation(self, prompt: str) -> None:
        """Mark session as generating and reset stream buffer."""
        # NOTE: Use epoch ms so we can compute elapsed without timezone handling.
        import time

        self._state[SessionKeys.IS_GENERATING.value] = True
        self._state[SessionKeys.GENERATING_PROMPT.value] = prompt
        self._state[SessionKeys.STREAM_BUFFER.value] = ""
        self._state[SessionKeys.STREAM_STARTED_AT_MS.value] = int(time.time() * 1000)

    def append_stream_delta(self, text: str) -> None:
        """Append streamed token(s) to session buffer."""
        if not text:
            return
        current = self._state.get(SessionKeys.STREAM_BUFFER.value, "")
        if not isinstance(current, str):
            current = str(current)
        self._state[SessionKeys.STREAM_BUFFER.value] = current + text

    def finish_generation(self) -> None:
        """Clear generation flags and stream buffer."""
        self._state[SessionKeys.IS_GENERATING.value] = False
        self._state.pop(SessionKeys.GENERATING_PROMPT.value, None)
        self._state[SessionKeys.STREAM_BUFFER.value] = ""
        self._state.pop(SessionKeys.STREAM_STARTED_AT_MS.value, None)

    def is_generating(self) -> bool:
        return bool(self._state.get(SessionKeys.IS_GENERATING.value, False))

    def get_generating_prompt(self) -> Optional[str]:
        value = self._state.get(SessionKeys.GENERATING_PROMPT.value)
        if not value:
            return None
        return str(value)

    def get_stream_buffer(self) -> str:
        value = self._state.get(SessionKeys.STREAM_BUFFER.value, "")
        if isinstance(value, str):
            return value
        return str(value)

    def get_stream_started_at_ms(self) -> Optional[int]:
        value = self._state.get(SessionKeys.STREAM_STARTED_AT_MS.value)
        if value is None:
            return None
        try:
            return int(value)
        except Exception:
            return None
    # endregion generation / streaming state

    # region agent cache
    def set_cached_agent(self, agent: Any, dataframe_hash: str) -> None:
        self._state[SessionKeys.CACHED_AGENT.value] = agent
        self._state[SessionKeys.CACHED_AGENT_DATAFRAME_HASH.value] = dataframe_hash

    def get_cached_agent(self) -> Optional[Any]:
        return self._state.get(SessionKeys.CACHED_AGENT.value)

    def get_cached_agent_dataframe_hash(self) -> Optional[str]:
        value = self._state.get(SessionKeys.CACHED_AGENT_DATAFRAME_HASH.value)
        if not value:
            return None
        return str(value)

    def clear_cached_agent(self) -> None:
        self._state.pop(SessionKeys.CACHED_AGENT.value, None)
        self._state.pop(SessionKeys.CACHED_AGENT_DATAFRAME_HASH.value, None)
    # endregion agent cache

    def reset_chat_history(self) -> None:
        self._state[SessionKeys.CHAT_HISTORY.value] = []
