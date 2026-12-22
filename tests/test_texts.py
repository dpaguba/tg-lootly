import pytest

from lootly.texts import TEXTS, text


@pytest.mark.parametrize("code", ["uk", "uk-UA"])
def test_ukrainian_users_get_ukrainian(code):
    assert text("start", code) == TEXTS["uk"]["start"]


@pytest.mark.parametrize("code", ["en", "de", None, ""])
def test_everyone_else_gets_english(code):
    assert text("start", code) == TEXTS["en"]["start"]


def test_both_languages_have_the_same_keys():
    assert TEXTS["en"].keys() == TEXTS["uk"].keys()


def test_no_em_dashes_in_any_text():
    for language in TEXTS.values():
        for value in language.values():
            assert "—" not in value
