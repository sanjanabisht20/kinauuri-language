# kinnauri

A beginner-friendly Python library for working with the **Kinnauri** language spoken in the Kinnaur district of Himachal Pradesh, India.

`kinnauri` provides Devanagari-aware text normalization and tokenization, a JSON-backed Kinnauri–Hindi–English vocabulary dictionary, a modular **prototype** dictionary-based translation engine, and a simple command-line interface (CLI).

> **Important Prototype & Dialect Notice**
>
> The translation system in `kinnauri` is currently a **prototype dictionary-based engine** backed by a small starter dataset (`kinnauri/data/vocabulary.json`) compiled only from publicly documented Kinnauri linguistic and lexical sources.
>
> Kinnauri encompasses multiple regional dialects (such as Lower Kinnauri, Upper Kinnauri, Pangi, and Chitkuli) with distinct vocabulary and rich grammatical morphology (including dual pronouns, honorifics, and verb agreement). This prototype does not perform full morphological inflection or assume uniform vocabulary across all dialects. The vocabulary dataset is kept separate from the translation engine so you can easily add verified words or load your own JSON datasets.

---

## Features

- **Devanagari Text Processing**: Unicode NFC normalization, zero-width character cleanup, extra whitespace normalization, and Devanagari punctuation handling (`।`, `॥`, `॰`).
- **Devanagari-Aware Tokenization**: Keeps base consonants together with combining marks (matras, anusvara, chandrabindu, nukta, halant/virama) instead of splitting words incorrectly.
- **JSON Vocabulary Dictionary**:
  - Look up Kinnauri words to retrieve Hindi and English meanings.
  - Search across Kinnauri (Devanagari), transliteration, Hindi, and English.
  - Add new entries with duplicate detection, dialect labels, and source/verification metadata.
  - Save and load vocabulary files in UTF-8 JSON.
- **Prototype Bidirectional Translation**:
  - Kinnauri ↔ Hindi
  - Kinnauri ↔ English
  - Greedy phrase-and-word matching with clear diagnostics (`is_complete`, `matched_terms`, `missing_terms`, `message`) when vocabulary is unavailable.
- **Zero External Runtime Dependencies**: Built with Python 3.11+ standard library (`pytest` only needed for running tests).
- **Command-Line Interface (`kinnauri`)**: Translate, look up, search, add words, tokenize, and inspect dataset info from your terminal.

---

## Installation

Requires **Python 3.11 or newer**.

Clone or open the project directory and install in editable mode:

```bash
pip install -e .
```

To install with development/test dependencies (`pytest`):

```bash
pip install -e ".[dev]"
```

Verify installation:

```python
import kinnauri
print(kinnauri.__version__)
```

---

## Quick Start (Python Examples)

### 1. Text Normalization and Tokenization

```python
from kinnauri import (
    clean_text,
    is_devanagari,
    normalize_text,
    tokenize,
    tokenize_sentences,
)

raw = "  डाल,   खम्बी योड?  "
print(clean_text(raw))                  # "डाल, खम्बी योड?"
print(normalize_text(raw, remove_punctuation=True))  # "डाल खम्बी योड"
print(tokenize(raw))                    # ["डाल", "खम्बी", "योड"]
print(tokenize(raw, keep_punctuation=True))  # ["डाल", ",", "खम्बी", "योड", "?"]
print(is_devanagari(raw))               # True
print(tokenize_sentences("डाल। खम्बी योड?"))  # ["डाल।", "खम्बी योड?"]
```

### 2. Dictionary Lookup and Search

```python
from kinnauri import KinnauriDictionary

dictionary = KinnauriDictionary()

# Exact lookup
entry = dictionary.lookup("होलासे")
print(entry.hindi)    # ['धन्यवाद', 'शुक्रिया']
print(entry.english)  # ['thank you', 'thanks']

# Direct meaning helpers
print(dictionary.get_hindi_meaning("ति"))    # ['पानी', 'जल']
print(dictionary.get_english_meaning("ति"))  # ['water']

# Search across Kinnauri, Hindi, English, and transliteration
for match in dictionary.search("water"):
    print(match.kinnauri, "->", match.hindi, "/", match.english)
```

### 3. Prototype Translation Examples

```python
from kinnauri import KinnauriTranslator

translator = KinnauriTranslator()

# Kinnauri -> English
res = translator.kinnauri_to_english("डाल, खम्बी योड?")
print(res.translated_text)  # "hello, how are you?"
print(res.is_complete)      # True
print(res.is_prototype)     # True

# Kinnauri -> Hindi
res = translator.kinnauri_to_hindi("ग एसा तोक")
print(res.translated_text)  # "मैं ठीक हूँ"

# Hindi -> Kinnauri
res = translator.hindi_to_kinnauri("नमस्ते, पानी")
print(res.translated_text)  # "डाल, ति"

# English -> Kinnauri (with missing word handling)
res = translator.english_to_kinnauri("hello mountain")
print(res.translated_text)  # "डाल [mountain]"
print(res.is_complete)      # False
print(res.missing_terms)    # ["mountain"]
print(res.message)          # Clear prototype message explaining missing vocabulary
```

---

## How to Add New Vocabulary

You can expand the dictionary without modifying the translation engine code.

### Option A: Using Python (`KinnauriDictionary` or `KinnauriTranslator`)

```python
from kinnauri import KinnauriDictionary

dictionary = KinnauriDictionary()

dictionary.add_word(
    kinnauri="कीम्",
    hindi=["घर"],
    english=["house", "home"],
    transliteration="kim",
    part_of_speech="noun",
    dialect="Standard/Lower Kinnauri",
    source="Verified fieldwork note",
    verified=True,
    overwrite=True,  # Set True only if updating an existing entry
)

# Save to your own JSON vocabulary file
dictionary.save("my_kinnauri_vocab.json")

# Reload later
custom_dict = KinnauriDictionary(vocab_path="my_kinnauri_vocab.json")
```

### Option B: Editing JSON Directly

Vocabulary files follow a simple UTF-8 JSON structure:

```json
{
  "metadata": {
    "name": "My Kinnauri Vocabulary",
    "version": "0.1.0",
    "is_prototype_dataset": true,
    "script": "Devanagari"
  },
  "entries": [
    {
      "kinnauri": "ति",
      "transliteration": "ti",
      "hindi": ["पानी", "जल"],
      "english": ["water"],
      "part_of_speech": "noun",
      "dialect": "Standard/Lower Kinnauri",
      "notes": "",
      "source": "Anju Saxena / Brill IDS",
      "verified": true
    }
  ]
}
```

---

## Command-Line Interface (CLI)

After installing with `pip install -e .`, use the `kinnauri` command (or `python -m kinnauri`):

```bash
# Inspect dataset information
kinnauri info

# Translate between kinnauri, hindi, and english
kinnauri translate "डाल, खम्बी योड?" --from kinnauri --to english
kinnauri translate "नमस्ते, पानी" --from hindi --to kinnauri

# Look up a Kinnauri word
kinnauri lookup "होलासे"

# Search across all fields
kinnauri search "water"

# Tokenize Devanagari text
kinnauri tokenize "डाल, खम्बी योड?" --keep-punctuation

# Add a word to a custom JSON vocabulary file
kinnauri add --kinnauri "ति" --hindi "पानी, जल" --english "water" --verified --vocab my_vocab.json
```

---

## Running Examples and Tests

Run the example scripts:

```bash
python examples/basic_usage.py
python examples/translation_example.py
```

Run the automated test suite with `pytest`:

```bash
pytest
```

---

## Project Structure

```text
kinnauri/
    __init__.py
    __main__.py
    cli.py
    dictionary.py
    tokenizer.py
    translator.py
    utils.py
    data/
        vocabulary.json
tests/
    test_cli.py
    test_dictionary.py
    test_tokenizer.py
    test_translator.py
examples/
    basic_usage.py
    translation_example.py
README.md
LICENSE
pyproject.toml
requirements.txt
.gitignore
```

---

## Current Limitations

1. **Prototype Translation Engine**: Translation is currently dictionary- and phrase-lookup-based. It does not handle sentence-level grammar reordering, verb conjugation, case markers, or inflectional morphology.
2. **Small Starter Vocabulary**: The bundled `kinnauri/data/vocabulary.json` intentionally includes only a small set of verified Kinnauri words and phrases rather than unverified or invented entries.
3. **Dialect Diversity**: Kinnauri varieties (Lower Kinnauri, Upper Kinnauri, Pangi, Chitkuli, etc.) differ in lexicon, phonology, and grammar; entries from one variety may not generalize to all speakers.
4. **Script Variation**: Devanagari spelling of Kinnauri sounds (such as retroflex, velar nasal `ङ`, or vowel length) can vary across community resources.

---

## Future Improvements

- Expand the verified vocabulary dataset in collaboration with native Kinnauri speakers and linguistic corpora, tagged with per-dialect metadata.
- Add morphological analysis / stemming support for Kinnauri noun cases, dual/plural markers, and verbal suffixes.
- Add phonetic/transliteration normalization (Devanagari ↔ Roman/IPA).
- Train or integrate statistical / neural parallel-corpus translation models once sufficient verified parallel Kinnauri–Hindi–English data is curated.

---

## License

MIT License. See [LICENSE](LICENSE).
