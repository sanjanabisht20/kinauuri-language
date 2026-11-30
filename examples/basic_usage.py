"""Basic usage examples for text processing and dictionary lookup in `kinnauri`."""

from kinnauri import (
    KinnauriDictionary,
    is_devanagari,
    normalize_text,
    tokenize,
)


def main() -> None:
    sample_text = "  डाल,   खम्बी योड?  "
    cleaned = normalize_text(sample_text)
    tokens = tokenize(sample_text)

    print("Original   :", repr(sample_text))
    print("Normalized :", cleaned)
    print("Tokens     :", tokens)
    print("Devanagari :", is_devanagari(sample_text))

    dictionary = KinnauriDictionary()
    print("\nLoaded entries:", len(dictionary))

    entry = dictionary.lookup("होलासे")
    print(f"Lookup '{entry.kinnauri}': Hindi={entry.hindi}, English={entry.english}")

    print("\nSearch for 'water':")
    for match in dictionary.search("water"):
        print(f"  {match.kinnauri} ({match.transliteration}) -> {match.hindi} / {match.english}")


if __name__ == "__main__":
    main()
