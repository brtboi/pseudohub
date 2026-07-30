import pytest

from pseudohub.cli import build_parser, main


def test_parser_get_defaults():
    args = build_parser().parse_args(["get", "Si"])
    assert args.command == "get"
    assert args.element == "Si"
    assert args.kind == "nc"
    assert args.relativity == "sr"
    assert args.generator == "pbe"
    assert args.accuracy == "standard"
    assert args.format == "upf"


def test_parser_hints_defaults():
    args = build_parser().parse_args(["hints", "Fe", "--level", "high"])
    assert args.command == "hints"
    assert args.level == "high"


def test_main_invalid_combo_exits_nonzero(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["get", "Fe", "--kind", "paw", "--generator", "pw",
              "--accuracy", "stringent", "--version", "11"])
    assert excinfo.value.code == 1
    captured = capsys.readouterr()
    assert "did you mean" in captured.err
    assert "paw-sr-11" in captured.err


def test_main_unknown_provider_exits_nonzero(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--provider", "not-a-provider", "get", "Si"])
    assert excinfo.value.code == 1
    captured = capsys.readouterr()
    assert "Unknown provider" in captured.err
