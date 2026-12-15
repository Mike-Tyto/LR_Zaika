from unittest.mock import Mock, patch
from datetime import datetime
import pytest

import text_utils


@pytest.mark.parametrize(
    "text, expected",
    [
        ("топот", True),
        ("А роза упала, на лапу Азора!", True),
        ("Python", False),
        ("", True),
        ("Казак", True),
        ("12321", True),
    ],
)
def test_is_palindrome(text, expected):
    assert text_utils.is_palindrome(text) is expected


def test_word_count_repeated_words():
    assert text_utils.word_count("кот кот пёс кот") == {"кот": 3, "пёс": 1}


def test_word_count_case_and_punctuation():
    assert text_utils.word_count("Привет, ПРИВЕТ! привет.") == {"привет": 3}


def test_word_count_empty():
    assert text_utils.word_count("") == {}


def test_word_count_type_error():
    with pytest.raises(TypeError, match="Ожидается строка"):
        text_utils.word_count(123)


def test_word_count_uses_long_fixture(long_text):
    result = text_utils.word_count(long_text)
    assert result["python"] == 2
    assert result["тестирование"] == 2


def test_long_fixture_contains_expected_words(long_text):
    result = text_utils.word_count(long_text)
    assert "программирования" in result
    assert result["задачи"] == 1


@pytest.mark.parametrize(
    "hour, expected",
    [
        (8, "Доброе утро"),
        (14, "Добрый день"),
        (20, "Добрый вечер"),
    ],
)
def test_greeting(hour, expected):
    fixed_datetime = Mock()
    fixed_datetime.now.return_value = datetime(2024, 1, 1, hour, 0)
    with patch("text_utils.datetime", fixed_datetime):
        assert text_utils.greeting() == expected


def test_get_quote_success():
    response = Mock()
    response.json.return_value = {"text": "Цитата для теста"}
    with patch("text_utils.requests.get", return_value=response) as mocked_get:
        assert text_utils.get_quote() == "Цитата для теста"
    mocked_get.assert_called_once_with("https://api.example.com/quote")
    response.raise_for_status.assert_called_once_with()


def test_get_quote_http_error():
    response = Mock()
    response.raise_for_status.side_effect = RuntimeError("HTTP error")
    with patch("text_utils.requests.get", return_value=response):
        with pytest.raises(RuntimeError, match="HTTP error"):
            text_utils.get_quote()


@pytest.mark.parametrize(
    "source, expected",
    [
        ("hello world", "Hello World"),
        ("пРИВЕТ мир", "Привет Мир"),
        ("", ""),
        ("one   two", "One Two"),
    ],
)
def test_capitalize_words(source, expected):
    assert text_utils.capitalize_words(source) == expected


def test_capitalize_words_type_error():
    with pytest.raises(TypeError):
        text_utils.capitalize_words(None)
