from backend.guardrails.output_guardrail import (
    sanitize_output,
    sanitize_error_message
)


def test_empty_output_returns_safe_message():
    result = sanitize_output("")

    assert "Sorry" in result


def test_none_output_returns_safe_message():
    result = sanitize_output(None)

    assert "Sorry" in result


def test_sensitive_pattern_filtered():
    result = sanitize_output("Traceback: something broke")

    assert "Sorry" in result


def test_sql_error_filtered():
    result = sanitize_output("sqlalchemy.exc.DatabaseError")

    assert "Sorry" in result


def test_normal_response_passes():
    result = sanitize_output("Here are hotels in London")

    assert result == "Here are hotels in London"


def test_long_response_truncated():
    long_text = "a" * 5000

    result = sanitize_output(long_text)

    assert "[response truncated]" in result
    assert len(result) < 4100


def test_sanitize_error_message():
    result = sanitize_error_message(Exception("boom"))

    assert "Sorry" in result