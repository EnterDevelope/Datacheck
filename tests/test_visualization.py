import pandas as pd

from datacheck.services.visualization import (
    VisualizationIntent,
    detect_intent,
    suggest_visualizations,
)


def test_detect_intent_identifies_direct_request():
    assert detect_intent("막대 그래프 그려줘") == VisualizationIntent.DIRECT


def test_detect_intent_identifies_ambiguous_request():
    assert detect_intent("데이터 좀 보여줘") == VisualizationIntent.AMBIGUOUS


def test_suggest_visualizations_returns_options():
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2023-01-01", periods=3, freq="D"),
            "value": [1, 2, 3],
            "category": ["a", "b", "a"],
        }
    )
    options = suggest_visualizations(df)
    assert len(options) >= 2
    assert any(option.chart_type == "line" for option in options)

