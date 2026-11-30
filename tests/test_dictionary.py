"""Tests for KinnauriDictionary lookup, search, addition, and JSON persistence."""

from pathlib import Path

import pytest

from kinnauri import (
    DuplicateWordError,
    InvalidVocabularyError,
    KinnauriDictionary,
    WordNotFoundError,
)


def test_default_dictionary_loads_verified_sample_data() -> None:
    dictionary = KinnauriDictionary()
    assert len(dictionary) > 0
    assert "डाल" in dictionary
    assert dictionary.metadata.get("is_prototype_dataset") is True


def test_dictionary_lookup_and_meanings() -> None:
    dictionary = KinnauriDictionary()
    entry = dictionary.lookup("होलासे")
    assert "धन्यवाद" in entry.hindi
    assert "thank you" in entry.english
    assert dictionary.get_hindi_meaning("ति") == ["पानी", "जल"]
    assert dictionary.get_english_meaning("ति") == ["water"]


def test_dictionary_missing_word_raises_helpful_error() -> None:
    dictionary = KinnauriDictionary()
    assert dictionary.get_entry("अज्ञातशब्द") is None
    with pytest.raises(WordNotFoundError, match="No dictionary entry found"):
        dictionary.lookup("अज्ञातशब्द")


def test_add_word_and_duplicate_handling() -> None:
    dictionary = KinnauriDictionary(load_default=False)
    added = dictionary.add_word(
        kinnauri="डाल",
        hindi="नमस्ते",
        english="hello",
        dialect="Kinnauri test",
        verified=True,
    )
    assert added.kinnauri == "डाल"
    assert len(dictionary) == 1

    with pytest.raises(DuplicateWordError, match="already exists"):
        dictionary.add_word(
            kinnauri="डाल",
            hindi="नमस्कार",
            english="greetings",
        )

    updated = dictionary.add_word(
        kinnauri="डाल",
        hindi=["नमस्ते", "नमस्कार"],
        english=["hello", "greetings"],
        overwrite=True,
    )
    assert updated.hindi == ["नमस्ते", "नमस्कार"]
    assert len(dictionary) == 1


def test_search_across_fields() -> None:
    dictionary = KinnauriDictionary()
    water_matches = dictionary.search("water")
    assert any(entry.kinnauri == "ति" for entry in water_matches)

    hindi_matches = dictionary.search("पानी", field="hindi")
    assert any(entry.kinnauri == "ति" for entry in hindi_matches)

    translit_matches = dictionary.search("holaase", field="transliteration")
    assert any(entry.kinnauri == "होलासे" for entry in translit_matches)


def test_save_and_load_json_roundtrip(tmp_path: Path) -> None:
    vocab_file = tmp_path / "custom_vocab.json"
    dictionary = KinnauriDictionary(load_default=False)
    dictionary.add_word(
        kinnauri="ति",
        hindi=["पानी"],
        english=["water"],
        source="Anju Saxena / Brill IDS",
        verified=True,
    )
    saved_path = dictionary.save(vocab_file)
    assert saved_path.exists()

    reloaded = KinnauriDictionary(vocab_path=vocab_file)
    assert len(reloaded) == 1
    assert reloaded.get_english_meaning("ति") == ["water"]


def test_invalid_inputs_and_malformed_json(tmp_path: Path) -> None:
    dictionary = KinnauriDictionary()

    with pytest.raises(ValueError):
        dictionary.add_word(kinnauri="   ", hindi="पानी", english="water")

    with pytest.raises(ValueError):
        dictionary.add_word(kinnauri="ति", hindi="", english="water")

    with pytest.raises(ValueError):
        dictionary.search("   ")

    with pytest.raises(ValueError):
        dictionary.search("water", field="bad_field")  # type: ignore[arg-type]

    missing_file = tmp_path / "does_not_exist.json"
    with pytest.raises(FileNotFoundError):
        KinnauriDictionary(vocab_path=missing_file)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(InvalidVocabularyError):
        KinnauriDictionary(vocab_path=bad_json)

    incomplete_json = tmp_path / "incomplete.json"
    incomplete_json.write_text('{"entries": [{"kinnauri": "ति"}]}', encoding="utf-8")
    with pytest.raises(InvalidVocabularyError):
        KinnauriDictionary(vocab_path=incomplete_json)
