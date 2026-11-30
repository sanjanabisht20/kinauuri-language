"""Tests for prototype dictionary-based Kinnauri translation."""

import pytest

from kinnauri import KinnauriDictionary, KinnauriTranslator


def test_kinnauri_to_english_and_hindi_single_words() -> None:
    translator = KinnauriTranslator()
    assert translator.is_prototype is True

    en_res = translator.kinnauri_to_english("होलासे")
    assert en_res.is_prototype is True
    assert en_res.is_complete is True
    assert en_res.translated_text == "thank you"
    assert en_res.missing_terms == []

    hi_res = translator.kinnauri_to_hindi("डाल")
    assert hi_res.is_complete is True
    assert hi_res.translated_text == "नमस्ते"


def test_hindi_and_english_to_kinnauri() -> None:
    translator = KinnauriTranslator()

    from_hi = translator.hindi_to_kinnauri("नमस्ते, पानी")
    assert from_hi.is_complete is True
    assert from_hi.translated_text == "डाल, ति"

    from_en = translator.english_to_kinnauri("hello water")
    assert from_en.is_complete is True
    assert from_en.translated_text == "डाल ति"


def test_multiword_phrase_translation_inside_sentence() -> None:
    translator = KinnauriTranslator()
    result = translator.kinnauri_to_english("डाल, खम्बी योड?")
    assert result.is_complete is True
    assert result.translated_text == "hello, how are you?"


def test_missing_vocabulary_returns_clear_message() -> None:
    translator = KinnauriTranslator()
    result = translator.kinnauri_to_english("डाल अनजानशब्द")

    assert result.is_complete is False
    assert result.missing_terms == ["अनजानशब्द"]
    assert "[अनजानशब्द]" in result.translated_text
    assert "Partial prototype translation" in result.message
    assert "add_vocabulary" in result.message


def test_completely_unavailable_translation() -> None:
    translator = KinnauriTranslator()
    result = translator.english_to_kinnauri("untranslatedword")

    assert result.is_complete is False
    assert result.missing_terms == ["untranslatedword"]
    assert "Translation unavailable" in result.message


def test_translator_with_custom_added_vocabulary() -> None:
    dictionary = KinnauriDictionary(load_default=False)
    translator = KinnauriTranslator(dictionary=dictionary)

    before = translator.kinnauri_to_english("ति")
    assert before.is_complete is False

    translator.add_vocabulary(
        kinnauri="ति",
        hindi="पानी",
        english="water",
        source="Anju Saxena / Brill IDS",
        verified=True,
    )
    after = translator.kinnauri_to_english("ति")
    assert after.is_complete is True
    assert after.translated_text == "water"


def test_translator_invalid_inputs() -> None:
    translator = KinnauriTranslator()

    with pytest.raises(ValueError, match="empty"):
        translator.translate("   ", source="kinnauri", target="english")

    with pytest.raises(ValueError, match="Unsupported language"):
        translator.translate("डाल", source="french", target="english")

    with pytest.raises(ValueError, match="must be different"):
        translator.translate("डाल", source="kinnauri", target="kinnauri")

    with pytest.raises(TypeError):
        translator.kinnauri_to_english(123)  # type: ignore[arg-type]
