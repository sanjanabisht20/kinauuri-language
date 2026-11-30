"""Tests for text normalization, cleaning, and tokenization."""

import unicodedata

import pytest

from kinnauri import (
    clean_text,
    contains_devanagari,
    extract_devanagari_tokens,
    is_devanagari,
    normalize_text,
    normalize_unicode,
    strip_punctuation,
    tokenize,
    tokenize_sentences,
)


def test_clean_text_collapses_spaces_and_zero_width() -> None:
    raw = "  \u200bडाल   खम्बी\t\nयोड   "
    assert clean_text(raw) == "डाल खम्बी योड"


def test_normalize_unicode_nfc() -> None:
    # Decomposed NFD Devanagari nukta sequence vs composed NFC
    decomposed = unicodedata.normalize("NFD", "क़")
    normalized = normalize_unicode(decomposed, form="NFC")
    assert normalized == unicodedata.normalize("NFC", "क़")


def test_normalize_text_options() -> None:
    raw = "  डाल,   Hello   WORLD!  "
    assert normalize_text(raw, lowercase_latin=True, remove_punctuation=True) == "डाल hello world"


def test_strip_punctuation_handles_devanagari_danda() -> None:
    assert strip_punctuation("ग एसा तोक।") == "ग एसा तोक"
    assert strip_punctuation("खम्बी योड?!") == "खम्बी योड"


def test_script_detection_helpers() -> None:
    assert is_devanagari("डाल, होलासे!") is True
    assert is_devanagari("hello") is False
    assert is_devanagari("डाल hello") is False
    assert contains_devanagari("डाल hello") is True
    assert contains_devanagari("hello 123") is False
    assert is_devanagari("   ") is False


def test_tokenize_keeps_devanagari_matras_and_halant_intact() -> None:
    # Ensures combining marks (matras, anusvara, halant) stay attached to base letters
    text = "होलासे, खम्बी योड? कीम्।"
    assert tokenize(text) == ["होलासे", "खम्बी", "योड", "कीम्"]


def test_tokenize_keep_punctuation() -> None:
    text = "डाल, खम्बी योड?"
    assert tokenize(text, keep_punctuation=True) == [
        "डाल",
        ",",
        "खम्बी",
        "योड",
        "?",
    ]


def test_tokenize_mixed_scripts_and_empty() -> None:
    assert tokenize("") == []
    assert tokenize("   ") == []
    assert tokenize("डाल hello-world it's", lowercase_latin=True) == [
        "डाल",
        "hello-world",
        "it's",
    ]


def test_tokenize_sentences() -> None:
    text = "डाल। खम्बी योड? ग एसा तोक!"
    assert tokenize_sentences(text) == ["डाल।", "खम्बी योड?", "ग एसा तोक!"]


def test_extract_devanagari_tokens() -> None:
    text = "Hello डाल and होलासे!"
    assert extract_devanagari_tokens(text) == ["डाल", "होलासे"]


@pytest.mark.parametrize("bad_input", [None, 123, ["डाल"]])
def test_tokenizer_and_normalizer_reject_invalid_types(bad_input: object) -> None:
    with pytest.raises(TypeError):
        tokenize(bad_input)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        normalize_text(bad_input)  # type: ignore[arg-type]


def test_normalize_unicode_invalid_form() -> None:
    with pytest.raises(ValueError):
        normalize_unicode("डाल", form="INVALID")  # type: ignore[arg-type]
