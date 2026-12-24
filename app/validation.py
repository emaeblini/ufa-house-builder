import re


def format_phone(value: str):
    if not re.fullmatch(r"\+?[0-9() \-]+", value):
        return ""
    digits = re.sub(r"[^0-9]", "", value)
    if value.startswith("+") and not digits.startswith("7"):
        return ""
    if len(digits) == 11 and digits[0] in "78":
        digits = digits[1:]
    elif len(digits) != 10 or value.startswith("+"):
        return ""
    if digits[0] not in "3489":
        return ""
    return f"+7 ({digits[:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:]}"


def valid_name(value: str):
    if not 2 <= len(value) <= 100:
        return False
    if not value[0].isalpha() or not value[-1].isalpha():
        return False
    for char in value:
        if not char.isalpha() and char not in " -":
            return False
    return True


def display_phone(value: str):
    return format_phone(value) or value


def parse_coordinates(latitude, longitude):
    if latitude in ("", None) and longitude in ("", None):
        return None, None
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (ValueError, TypeError):
        raise ValueError("Укажите обе координаты или оставьте оба поля пустыми.")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Проверьте широту и долготу.")
    return latitude, longitude
