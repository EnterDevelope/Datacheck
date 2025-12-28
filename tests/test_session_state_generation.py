from __future__ import annotations

import pandas as pd

from datacheck.models.session_state import DatasetMeta, SessionStore


def test_generation_state_start_append_finish() -> None:
    state: dict = {}
    session = SessionStore(state)

    assert session.is_generating() is False
    assert session.get_stream_buffer() == ""

    session.start_generation("hello")
    assert session.is_generating() is True
    assert session.get_generating_prompt() == "hello"
    assert session.get_stream_started_at_ms() is not None

    session.append_stream_delta("A")
    session.append_stream_delta("B")
    assert session.get_stream_buffer() == "AB"

    session.finish_generation()
    assert session.is_generating() is False
    assert session.get_generating_prompt() is None
    assert session.get_stream_buffer() == ""
    assert session.get_stream_started_at_ms() is None


def test_set_dataframe_clears_generation_and_agent_cache() -> None:
    state: dict = {}
    session = SessionStore(state)

    session.start_generation("hello")
    session.set_cached_agent(object(), dataframe_hash="abc")
    assert session.is_generating() is True
    assert session.get_cached_agent() is not None

    df = pd.DataFrame({"a": [1, 2, 3]})
    meta = DatasetMeta(
        name="x.csv",
        row_count=3,
        column_names=["a"],
        size_bytes=123,
        sha256="abc",
    )
    session.set_dataframe(df, sha256="abc", meta=meta)

    assert session.is_generating() is False
    assert session.get_cached_agent() is None
    assert session.get_cached_agent_dataframe_hash() is None


