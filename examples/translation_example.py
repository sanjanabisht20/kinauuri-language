"""Prototype translation and vocabulary expansion example for `kinnauri`."""

from kinnauri import KinnauriTranslator


def main() -> None:
    translator = KinnauriTranslator()

    print("=== Kinnauri -> English ===")
    res1 = translator.kinnauri_to_english("डाल, खम्बी योड?")
    print("Source     :", res1.source_text)
    print("Translated :", res1.translated_text)
    print("Status     :", res1.message)

    print("\n=== Kinnauri -> Hindi ===")
    res2 = translator.kinnauri_to_hindi("ग एसा तोक")
    print("Source     :", res2.source_text)
    print("Translated :", res2.translated_text)

    print("\n=== Hindi -> Kinnauri ===")
    res3 = translator.hindi_to_kinnauri("नमस्ते, पानी")
    print("Source     :", res3.source_text)
    print("Translated :", res3.translated_text)

    print("\n=== English -> Kinnauri (with missing term) ===")
    res4 = translator.english_to_kinnauri("hello mountain")
    print("Translated :", res4.translated_text)
    print("Missing    :", res4.missing_terms)
    print("Status     :", res4.message)


if __name__ == "__main__":
    main()
