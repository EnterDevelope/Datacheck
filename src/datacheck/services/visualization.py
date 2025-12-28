"""Visualization suggestion utilities."""

from __future__ import annotations

import json
import time
import warnings
from enum import Enum
from typing import List

import pandas as pd
from pathlib import Path

from datacheck.models.session_state import VisualizationOption


class VisualizationIntent(str, Enum):
    DIRECT = "direct"
    AMBIGUOUS = "ambiguous"


CHART_KEYWORDS = {
    "bar",
    "line",
    "scatter",
    "hist",
    "box",
    "pie",
    "area",
    "chart",
    "plot",
    "그래프",
    "차트",
    "히스토그램",
    "박스",
}


def detect_intent(prompt: str) -> VisualizationIntent:
    content = prompt.lower()
    if any(keyword in content for keyword in CHART_KEYWORDS):
        return VisualizationIntent.DIRECT
    return VisualizationIntent.AMBIGUOUS


def _numeric_columns(df: pd.DataFrame) -> list[str]:
    return [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]


def _categorical_columns(df: pd.DataFrame) -> list[str]:
    return [col for col in df.columns if pd.api.types.is_string_dtype(df[col])]


def _datetime_columns(df: pd.DataFrame) -> list[str]:
    datetime_cols: list[str] = []
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_datetime64_any_dtype(series):
            datetime_cols.append(col)
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                # NOTE: 추천 로직은 원본 df를 변경하지 않도록 변환 결과를 할당하지 않습니다.
                pd.to_datetime(series, errors="raise", infer_datetime_format=True)
            datetime_cols.append(col)
        except (TypeError, ValueError, OverflowError):
            continue
    return datetime_cols


def suggest_visualizations(df: pd.DataFrame) -> List[VisualizationOption]:
    """Return a small set of visualization options derived from the dataframe."""
    # region debug instrumentation
    def _dbg(hypothesis_id: str, message: str, data: dict) -> None:
        try:
            payload = {
                "sessionId": "debug-session",
                "runId": "multi-turn",
                "hypothesisId": hypothesis_id,
                "location": "src/datacheck/services/visualization.py:suggest_visualizations",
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

    options: list[VisualizationOption] = []
    # NOTE: 추천 로직은 원본 df를 변경하지 않도록 얕은 복사본에서만 dtype 추정을 수행합니다.
    view_df = df.copy(deep=False)
    numeric = _numeric_columns(view_df)
    categorical = _categorical_columns(view_df)
    datetime_cols = _datetime_columns(view_df)
    _dbg(
        "V1",
        "column type detection",
        {
            "col_count": len(getattr(view_df, "columns", [])),
            "numeric_count": len(numeric),
            "categorical_count": len(categorical),
            "datetime_count": len(datetime_cols),
            "numeric_sample": numeric[:5],
            "categorical_sample": categorical[:5],
            "datetime_sample": datetime_cols[:5],
        },
    )

    if datetime_cols and numeric:
        options.append(
            VisualizationOption(
                chart_type="line",
                title="시계열 추이",
                description=f"{datetime_cols[0]} 대비 {numeric[0]}의 변화를 그립니다.",
                columns=[datetime_cols[0], numeric[0]],
            )
        )

    if numeric:
        options.append(
            VisualizationOption(
                chart_type="histogram",
                title="분포 히스토그램",
                description=f"{numeric[0]} 컬럼의 분포를 시각화합니다.",
                columns=[numeric[0]],
            )
        )

    if categorical and numeric:
        options.append(
            VisualizationOption(
                chart_type="bar",
                title="범주별 요약",
                description=f"{categorical[0]} 별 {numeric[0]} 평균을 계산합니다.",
                columns=[categorical[0], numeric[0]],
            )
        )

    _dbg("V2", "options built", {"option_count": len(options), "titles": [o.title for o in options]})
    return options[:3]

