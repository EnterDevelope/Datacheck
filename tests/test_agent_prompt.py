from unittest.mock import patch

import pandas as pd

from config.settings import Settings
from datacheck.models.session_state import DatasetMeta, VisualizationOption
from datacheck.services.agent import AgentService


def make_settings() -> Settings:
    return Settings(
        openai_api_key="sk-test",
        google_client_id="client-id",
        google_client_secret="client-secret",
    )


def make_metadata() -> DatasetMeta:
    return DatasetMeta(
        name="sample.csv",
        row_count=10,
        column_names=["date", "value"],
        size_bytes=100,
        sha256="hash",
    )


def test_compose_prompt_mentions_choice():
    df = pd.DataFrame({"date": [1, 2], "value": [10, 20]})
    settings = make_settings()
    meta = make_metadata()
    choice = VisualizationOption(
        chart_type="line",
        title="시계열",
        description="테스트",
        columns=["date", "value"],
    )

    with patch.object(AgentService, "_build_agent", return_value=object()):
        service = AgentService(settings=settings, dataframe=df, metadata=meta)
        prompt = service._compose_prompt("데이터 보여줘", choice)

    assert "사용자가" in prompt
    assert "date" in prompt

