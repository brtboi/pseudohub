import pytest

from pseudohub.elements import atomic_number, is_lanthanide, normalize_element


def test_normalize_symbol_case_insensitive():
    assert normalize_element("si") == "Si"
    assert normalize_element("SI") == "Si"
    assert normalize_element("Si") == "Si"


def test_normalize_from_int_and_numeric_string():
    assert normalize_element(14) == "Si"
    assert normalize_element("14") == "Si"


def test_normalize_unknown_symbol_raises():
    with pytest.raises(ValueError):
        normalize_element("Zz")


def test_normalize_unknown_number_raises():
    with pytest.raises(ValueError):
        normalize_element(999)


def test_atomic_number_roundtrip():
    assert atomic_number("Si") == 14
    assert atomic_number(14) == 14


def test_lanthanide_membership():
    assert is_lanthanide("La") is True
    assert is_lanthanide("Lu") is True
    assert is_lanthanide("Si") is False
    assert is_lanthanide("Y") is False  # Y is not a lanthanide despite being nearby
