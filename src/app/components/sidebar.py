"""Sidebar layout and file uploader."""

from __future__ import annotations

import humanize
import streamlit as st

from config.settings import Settings
from datacheck.models.session_state import DatasetMeta, SessionStore
from datacheck.services.data_loader import (
    DataLoaderError,
    FileTooLargeError,
    DataParsingError,
    load_dataframe,
)

humanize.i18n.activate("ko_KR")


def _render_dataset_meta(meta: DatasetMeta) -> None:
    with st.sidebar.expander("데이터 요약", expanded=True):
        st.metric("행 수", f"{meta.row_count:,}")
        st.metric("열 수", f"{len(meta.column_names)}")
        st.metric("파일 크기", humanize.naturalsize(meta.size_bytes, binary=False))
        st.caption(f"SHA-256: {meta.sha256[:10]}…")


def render_sidebar(settings: Settings, session: SessionStore) -> None:
    st.sidebar.markdown("## 데이터 업로드")
    uploaded_file = st.sidebar.file_uploader(
        "CSV 파일을 업로드하세요 (최대 500MB)",
        type=["csv"],
    )

    if uploaded_file is not None:
        current_df = session.get_dataframe()
        current_meta = session.get_dataset_meta()
        should_reload = (
            current_df is None
            or current_meta is None
            or current_meta.name != uploaded_file.name
        )
        if should_reload:
            try:
                df, meta, sha = load_dataframe(uploaded_file, settings)
                session.set_dataframe(df, sha, meta)
                st.sidebar.success("업로드가 완료되었습니다.")
            except FileTooLargeError as exc:
                st.sidebar.error(str(exc))
            except (DataParsingError, DataLoaderError) as exc:
                st.sidebar.error(f"파일을 읽는 중 오류가 발생했습니다: {exc}")

    meta = session.get_dataset_meta()
    if meta:
        _render_dataset_meta(meta)

