"""Upload validation and dataframe loading."""

from __future__ import annotations

import hashlib
import io
import logging
from typing import Tuple

import pandas as pd
import streamlit as st
from pandas.errors import ParserError
from streamlit.errors import StreamlitAPIException
from streamlit.runtime.uploaded_file_manager import UploadedFile

from config.settings import Settings
from datacheck.models.session_state import DatasetMeta

LOGGER = logging.getLogger(__name__)


class DataLoaderError(Exception):
    """Base error for data loading."""


class FileTooLargeError(DataLoaderError):
    """Raised when the uploaded file exceeds the limit."""


class DataParsingError(DataLoaderError):
    """Raised when pandas fails to parse the CSV."""


def _read_dataframe(cache_key: str, payload: bytes) -> pd.DataFrame:
    # NOTE:
    # 업로드 CSV는 인코딩이 UTF-8이 아닐 수 있습니다(예: cp949/euc-kr).
    # 기본 UTF-8 디코딩이 실패하면 흔한 인코딩으로 폴백 시도합니다.
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp949", "euc-kr", "latin1"):
        try:
            buffer = io.BytesIO(payload)
            return pd.read_csv(buffer, encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
            continue
    raise DataParsingError("CSV 인코딩을 해석할 수 없습니다. UTF-8 또는 CP949로 저장해 주세요.") from last_error


if hasattr(st, "cache_data"):
    _cached_parser = st.cache_data(show_spinner=False)(_read_dataframe)
else:
    _cached_parser = _read_dataframe


def _parse_dataframe(cache_key: str, payload: bytes) -> pd.DataFrame:
    try:
        return _cached_parser(cache_key, payload)
    except StreamlitAPIException:
        return _read_dataframe(cache_key, payload)


def _validate_file_size(size_bytes: int, settings: Settings) -> None:
    if size_bytes > settings.max_upload_bytes:
        raise FileTooLargeError(
            f"파일 크기가 제한({settings.max_upload_mb}MB)를 초과했습니다."
        )


def load_dataframe(
    file: UploadedFile, settings: Settings
) -> Tuple[pd.DataFrame, DatasetMeta, str]:
    """Validate and load the uploaded CSV file."""
    payload = file.getvalue()
    size_bytes = len(payload)
    _validate_file_size(size_bytes, settings)
    sha256 = hashlib.sha256(payload).hexdigest()

    try:
        df = _parse_dataframe(sha256, payload)
    except ParserError as exc:
        LOGGER.exception("CSV 파싱 실패")
        raise DataParsingError("CSV 파싱 중 오류가 발생했습니다.") from exc

    meta = DatasetMeta(
        name=file.name,
        row_count=len(df.index),
        column_names=[str(col) for col in df.columns],
        size_bytes=size_bytes,
        sha256=sha256,
    )
    LOGGER.info(
        "업로드 성공: name=%s rows=%s cols=%s size=%s bytes",
        meta.name,
        meta.row_count,
        len(meta.column_names),
        size_bytes,
    )
    return df, meta, sha256
