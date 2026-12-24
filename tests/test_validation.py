import pytest

from app.validation import display_phone, format_phone, valid_name


@pytest.mark.parametrize("phone", [
    "89121232123", "+7 (912) 123-21-23", "9121232123", "79121232123",
])
def test_phone_format(phone):
    assert format_phone(phone) == "+7 (912) 123-21-23"


@pytest.mark.parametrize("phone", [
    "", "123", "+7 (912) 123-21", "891212321234", "+8 (912) 123-21-23",
    "89abc121232123", "+7 (012) 123-21-23",
])
def test_bad_phones(phone):
    assert format_phone(phone) == ""


@pytest.mark.parametrize("name", ["Иван", "Анна-Мария", "Иван Петров", "John Smith"])
def test_valid_names(name):
    assert valid_name(name)


@pytest.mark.parametrize("name", ["", "А", "123", "Иван123", "Иван@Петров", "Иван@", "-Иван", "  "])
def test_bad_names(name):
    assert not valid_name(name)


def test_old_phone():
    assert display_phone("89178008390") == "+7 (917) 800-83-90"
    assert display_phone("123") == "123"
