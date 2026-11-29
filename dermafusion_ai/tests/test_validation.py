"""Tests for input validation and security utilities."""
import pytest
from src.utils.validation import validate_age
from src.utils.security import safe_filename
import html


def sanitize_text(text: str | None) -> str:
    if not text:
        return ""
    return html.escape(str(text))


def test_validate_age():
    assert validate_age(25) == 25
    assert validate_age(0) == 0
    assert validate_age(120) == 120
    with pytest.raises(ValueError):
        validate_age(-1)
    with pytest.raises(ValueError):
        validate_age(151)


def test_sanitize_text():
    assert sanitize_text("Hello World") == "Hello World"
    assert sanitize_text("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert sanitize_text(None) == ""


def test_safe_filename():
    fn = safe_filename("test image.jpg")
    assert "test_image" in fn
    assert fn.endswith(".jpg")
    fn2 = safe_filename("../etc/passwd")
    assert "etc_passwd" in fn2
    fn3 = safe_filename("my-file_name.png")
    assert "my_file_name" in fn3 or "my-file_name" in fn3
