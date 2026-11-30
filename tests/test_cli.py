"""Tests for the Kinnauri command-line interface."""

from pathlib import Path

from kinnauri.cli import main


def test_cli_translate_and_lookup(capsys) -> None:
    exit_code = main(["translate", "डाल", "--from", "kinnauri", "--to", "english"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "hello" in captured.out

    exit_code = main(["lookup", "ति"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "water" in captured.out


def test_cli_add_and_search_custom_vocab(tmp_path: Path, capsys) -> None:
    vocab_file = tmp_path / "cli_vocab.json"
    exit_code = main(
        [
            "add",
            "--kinnauri",
            "ति",
            "--hindi",
            "पानी, जल",
            "--english",
            "water",
            "--source",
            "Anju Saxena / Brill IDS",
            "--verified",
            "--vocab",
            str(vocab_file),
        ]
    )
    assert exit_code == 0
    assert vocab_file.exists()

    exit_code = main(["search", "water", "--vocab", str(vocab_file)])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "ति" in captured.out


def test_cli_error_returns_nonzero(capsys) -> None:
    exit_code = main(["lookup", "नहींहै"])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "Error:" in captured.err
