import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_placeholder_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(secret_key="change-me-" + "x" * 30)


def test_short_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(secret_key="too-short")
