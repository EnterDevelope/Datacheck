import pandas as pd
import pytest

from config.settings import Settings
from datacheck.services.data_loader import (
    FileTooLargeError,
    load_dataframe,
)


class DummyUpload:
    def __init__(self, name: str, content: bytes):
        self.name = name
        self._content = content

    def getvalue(self) -> bytes:
        return self._content


def make_settings(max_upload_mb: int = 5) -> Settings:
    return Settings(
        openai_api_key="sk-test",
        google_client_id="client-id",
        google_client_secret="client-secret",
        max_upload_mb=max_upload_mb,
    )


def test_load_dataframe_success():
    csv_bytes = b"col1,col2\n1,2\n3,4"
    file = DummyUpload("test.csv", csv_bytes)
    df, meta, sha = load_dataframe(file, make_settings())

    assert isinstance(df, pd.DataFrame)
    assert meta.row_count == 2
    assert len(sha) == 64


def test_load_dataframe_rejects_large_file():
    csv_bytes = b"a" * (2 * 1024 * 1024)
    file = DummyUpload("too_big.csv", csv_bytes)

    with pytest.raises(FileTooLargeError):
        load_dataframe(file, make_settings(max_upload_mb=1))

