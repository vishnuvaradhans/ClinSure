import pytest


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    monkeypatch.setenv("CLINSURE_DB_PATH", str(tmp_path / "test.sqlite3"))
    monkeypatch.setenv("CLINSURE_SEED_DEMO", "false")


@pytest.fixture(autouse=True)
def isolated_model_environment(monkeypatch):
    # Tests never inherit real credentials or accidentally run external inference.
    for name in ["ENABLE_IMAGE_MODEL", "MODEL_MODE", "HUGGINGFACE_MODEL_ID",
                 "HUGGINGFACE_MODEL_REVISION", "HUGGINGFACE_API_URL", "HUGGINGFACE_API_TOKEN",
                 "MODEL_TIMEOUT_SECONDS", "MODEL_MAX_RETRIES"]:
        monkeypatch.delenv(name, raising=False)
