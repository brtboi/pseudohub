import pytest

from pseudohub.exceptions import InvalidParameterError
from pseudohub.providers.pseudodojo import PseudoDojoProvider, TableSpec

provider = PseudoDojoProvider()


def test_param_string_bare_unversioned():
    spec = TableSpec("paw", "sr", None, "pw", "stringent")
    assert spec.param_string == "paw_pw_stringent"


def test_param_string_versioned():
    spec = TableSpec("nc", "sr", "04", "pbe", "standard")
    assert spec.param_string == "nc-sr-04_pbe_standard"


def test_param_string_fr_always_shown():
    spec = TableSpec("nc", "fr", "04", "pbe", "standard")
    assert spec.param_string == "nc-fr-04_pbe_standard"


def test_resolve_picks_newest_version_when_unspecified():
    # nc/sr/pbe/standard has both a "04" and a bare table -> should
    # prefer the versioned one.
    spec = provider._resolve_spec("nc", "sr", "pbe", "standard", None, "Si")
    assert spec.version == "04"


def test_resolve_explicit_version_used():
    spec = provider._resolve_spec("nc", "sr", "pbe", "standard", "05", "Si")
    assert spec.version == "05"


def test_resolve_never_auto_picks_3plus():
    spec = provider._resolve_spec("nc", "sr", "pbe", "standard", None, "La")
    assert spec.version != "04-3plus"


def test_resolve_3plus_requires_lanthanide():
    with pytest.raises(InvalidParameterError):
        provider._resolve_spec("nc", "sr", "pbe", "standard", "04-3plus", "Si")


def test_resolve_3plus_allowed_for_lanthanide():
    spec = provider._resolve_spec("nc", "sr", "pbe", "standard", "04-3plus", "La")
    assert spec.version == "04-3plus"


def test_resolve_invalid_combo_raises_with_suggestions():
    with pytest.raises(InvalidParameterError) as excinfo:
        provider._resolve_spec("paw", "sr", "pw", "stringent-typo", None, "Fe")
    # bad accuracy choice is caught before table lookup
    assert "accuracy" in str(excinfo.value)


def test_resolve_nonexistent_combo_suggests_close_matches():
    with pytest.raises(InvalidParameterError) as excinfo:
        provider._resolve_spec("paw", "sr", "pw", "stringent", "11", "Fe")
    assert excinfo.value.suggestions  # nonempty
    assert any("paw-sr-11" in s for s in excinfo.value.suggestions)
