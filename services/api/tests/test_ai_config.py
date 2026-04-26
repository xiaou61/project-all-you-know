from app.ai.config import ai_config_from_state
from app.core.crypto import decrypt_secret, encrypt_secret, mask_secret


def test_encrypt_secret_round_trip() -> None:
    encrypted = encrypt_secret("sk-test-secret")

    assert encrypted != "sk-test-secret"
    assert decrypt_secret(encrypted) == "sk-test-secret"


def test_mask_secret_never_returns_full_value() -> None:
    assert mask_secret("sk-abcdefghijklmnopqrstuvwxyz") == "sk-abc...wxyz"


def test_ai_config_from_state_prefers_runtime_config() -> None:
    config = ai_config_from_state(
        {
            "ai_config": {
                "api_key": "sk-test",
                "base_url": "https://api.example.com/v1",
                "model": "gpt-test",
                "embedding_model": "embed-test",
                "source": "user",
            }
        }
    )

    assert config is not None
    assert config.base_url == "https://api.example.com/v1"
    assert config.model == "gpt-test"
    assert config.embedding_model == "embed-test"

