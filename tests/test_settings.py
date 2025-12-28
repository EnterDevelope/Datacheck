from config.settings import Settings


def test_max_upload_bytes_property():
    settings = Settings(
        openai_api_key="sk-test",
        google_client_id="client-id",
        google_client_secret="client-secret",
        max_upload_mb=256,
    )

    assert settings.max_upload_bytes == 256 * 1024 * 1024



