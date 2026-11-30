"""Command-line interface for the Kinnauri Python library."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .dictionary import KinnauriDictionary, KinnauriError
from .tokenizer import tokenize
from .translator import KinnauriTranslator
from .utils import normalize_text


def _ensure_utf8_stdio() -> None:
    """Configure stdout/stderr to UTF-8 when supported (helpful on Windows)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def _split_csv_meanings(raw: str) -> list[str]:
    """Split comma-separated meanings into a cleaned list."""
    return [part.strip() for part in raw.split(",") if part.strip()]


def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="kinnauri",
        description=(
            "Kinnauri language toolkit (prototype dictionary-based translation, "
            "Devanagari text processing, and vocabulary search)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # translate
    translate_cmd = subparsers.add_parser(
        "translate",
        help="Translate text between Kinnauri, Hindi, and English (prototype).",
    )
    translate_cmd.add_argument("text", help="Text to translate.")
    translate_cmd.add_argument(
        "-s",
        "--from",
        dest="source",
        required=True,
        help="Source language (kinnauri, hindi, english).",
    )
    translate_cmd.add_argument(
        "-t",
        "--to",
        dest="target",
        required=True,
        help="Target language (kinnauri, hindi, english).",
    )
    translate_cmd.add_argument(
        "--vocab",
        help="Optional path to a custom JSON vocabulary file.",
    )

    # lookup
    lookup_cmd = subparsers.add_parser(
        "lookup",
        help="Look up exact Hindi and English meanings for a Kinnauri word.",
    )
    lookup_cmd.add_argument("word", help="Kinnauri word or phrase to look up.")
    lookup_cmd.add_argument("--vocab", help="Optional path to a custom JSON vocabulary file.")

    # search
    search_cmd = subparsers.add_parser(
        "search",
        help="Search vocabulary across Kinnauri, Hindi, English, or transliteration.",
    )
    search_cmd.add_argument("query", help="Search query.")
    search_cmd.add_argument(
        "--field",
        default="all",
        choices=("all", "kinnauri", "hindi", "english", "transliteration"),
        help="Field to search (default: all).",
    )
    search_cmd.add_argument(
        "--exact",
        action="store_true",
        help="Only return exact matches.",
    )
    search_cmd.add_argument("--vocab", help="Optional path to a custom JSON vocabulary file.")

    # add
    add_cmd = subparsers.add_parser(
        "add",
        help="Add a new vocabulary entry and save it to a JSON file.",
    )
    add_cmd.add_argument("--kinnauri", required=True, help="Kinnauri word in Devanagari.")
    add_cmd.add_argument(
        "--hindi",
        required=True,
        help="Hindi meaning(s), comma-separated for multiple.",
    )
    add_cmd.add_argument(
        "--english",
        required=True,
        help="English meaning(s), comma-separated for multiple.",
    )
    add_cmd.add_argument("--transliteration", default="", help="Optional Roman transliteration.")
    add_cmd.add_argument("--pos", default="", help="Optional part of speech.")
    add_cmd.add_argument("--dialect", default="unspecified", help="Dialect label.")
    add_cmd.add_argument("--source", default="user", help="Verification source.")
    add_cmd.add_argument("--verified", action="store_true", help="Mark entry as verified.")
    add_cmd.add_argument("--overwrite", action="store_true", help="Overwrite if word exists.")
    add_cmd.add_argument(
        "--vocab",
        required=True,
        help="Path to JSON vocabulary file to update or create.",
    )

    # tokenize
    tok_cmd = subparsers.add_parser(
        "tokenize",
        help="Tokenize Kinnauri/Devanagari or mixed-script text.",
    )
    tok_cmd.add_argument("text", help="Input text to tokenize.")
    tok_cmd.add_argument(
        "--keep-punctuation",
        action="store_true",
        help="Include punctuation marks as tokens.",
    )

    # normalize
    norm_cmd = subparsers.add_parser(
        "normalize",
        help="Normalize Unicode and clean whitespace in text.",
    )
    norm_cmd.add_argument("text", help="Input text to normalize.")
    norm_cmd.add_argument(
        "--remove-punctuation",
        action="store_true",
        help="Strip punctuation characters.",
    )

    # info
    info_cmd = subparsers.add_parser(
        "info",
        help="Show dataset summary and prototype limitations.",
    )
    info_cmd.add_argument("--vocab", help="Optional path to a custom JSON vocabulary file.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``kinnauri`` CLI."""
    _ensure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "translate":
            dictionary = KinnauriDictionary(vocab_path=args.vocab)
            translator = KinnauriTranslator(dictionary=dictionary)
            result = translator.translate(args.text, source=args.source, target=args.target)
            print(f"Translation ({result.source_language} -> {result.target_language}): {result.translated_text}")
            print(f"Status: {result.message}")
            if result.missing_terms:
                print(f"Missing terms: {', '.join(result.missing_terms)}")
            print(f"Note: {result.dialect_note}")
            return 0

        if args.command == "lookup":
            dictionary = KinnauriDictionary(vocab_path=args.vocab)
            entry = dictionary.lookup(args.word)
            print(f"Kinnauri : {entry.kinnauri}")
            if entry.transliteration:
                print(f"Phonetic : {entry.transliteration}")
            print(f"Hindi    : {', '.join(entry.hindi)}")
            print(f"English  : {', '.join(entry.english)}")
            print(f"Dialect  : {entry.dialect}")
            print(f"Source   : {entry.source} (verified={entry.verified})")
            return 0

        if args.command == "search":
            dictionary = KinnauriDictionary(vocab_path=args.vocab)
            matches = dictionary.search(args.query, field=args.field, exact=args.exact)
            if not matches:
                print(f"No vocabulary entries matched '{args.query}'.")
                return 0
            for entry in matches:
                phonetic = f" ({entry.transliteration})" if entry.transliteration else ""
                print(
                    f"- {entry.kinnauri}{phonetic} | "
                    f"Hindi: {', '.join(entry.hindi)} | "
                    f"English: {', '.join(entry.english)}"
                )
            return 0

        if args.command == "add":
            from pathlib import Path

            vocab_file = Path(args.vocab)
            if vocab_file.exists():
                dictionary = KinnauriDictionary(vocab_path=vocab_file)
            else:
                dictionary = KinnauriDictionary(load_default=False)

            entry = dictionary.add_word(
                kinnauri=args.kinnauri,
                hindi=_split_csv_meanings(args.hindi),
                english=_split_csv_meanings(args.english),
                transliteration=args.transliteration,
                part_of_speech=args.pos,
                dialect=args.dialect,
                source=args.source,
                verified=args.verified,
                overwrite=args.overwrite,
            )
            saved_path = dictionary.save(vocab_file)
            print(f"Added '{entry.kinnauri}' and saved dictionary to {saved_path}.")
            return 0

        if args.command == "tokenize":
            tokens = tokenize(args.text, keep_punctuation=args.keep_punctuation)
            print(tokens)
            return 0

        if args.command == "normalize":
            cleaned = normalize_text(
                args.text, remove_punctuation=args.remove_punctuation
            )
            print(cleaned)
            return 0

        if args.command == "info":
            dictionary = KinnauriDictionary(vocab_path=args.vocab)
            meta = dictionary.metadata
            print(f"Dataset     : {meta.get('name', 'Kinnauri Vocabulary')}")
            print(f"Entries     : {len(dictionary)}")
            print(f"Prototype   : {meta.get('is_prototype_dataset', True)}")
            print(f"Script      : {meta.get('script', 'Devanagari')}")
            if meta.get("note"):
                print(f"Note        : {meta['note']}")
            return 0

    except (KinnauriError, ValueError, TypeError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
