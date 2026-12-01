from ddp.core.security import (
    reveal_connection_secrets,
    reveal_secret,
    seal_connection_secrets,
    seal_secret,
)


def test_seal_and_reveal_roundtrip():
    sealed = seal_secret("s3cret-value")
    assert sealed.startswith("enc:")
    assert "s3cret-value" not in sealed
    assert reveal_secret(sealed) == "s3cret-value"


def test_seal_connection_secrets_masks_password_fields():
    sealed = seal_connection_secrets(
        {"host": "sftp.local", "password": "pw", "remote_path": "/data"}
    )
    assert sealed["host"] == "sftp.local"
    assert sealed["password"].startswith("enc:")
    revealed = reveal_connection_secrets(sealed)
    assert revealed["password"] == "pw"


def test_plaintext_legacy_secret_still_readable():
    assert reveal_secret("legacy-plain") == "legacy-plain"
