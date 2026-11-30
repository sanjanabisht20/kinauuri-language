"""Modular dictionary-based prototype translation engine for Kinnauri.

Notice:
    This translation engine is a **prototype** built on top of a separated,
    expandable vocabulary dictionary. Dictionary-based translation does not
    capture Kinnauri's full morphology, verb agreement, honorifics, or regional
    dialect variations across Kinnaur district.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .dictionary import KinnauriDictionary, VocabularyEntry
from .tokenizer import tokenize
from .utils import (
    DEVANAGARI_PUNCTUATION,
    is_punctuation_char,
    normalize_lookup_key,
    validate_non_empty_text,
)

SUPPORTED_LANGUAGES: tuple[str, ...] = ("kinnauri", "hindi", "english")

_LANGUAGE_ALIASES: dict[str, str] = {
    "kinnauri": "kinnauri",
    "kfk": "kinnauri",
    "knr": "kinnauri",
    "hindi": "hindi",
    "hi": "hindi",
    "hin": "hindi",
    "english": "english",
    "en": "english",
    "eng": "english",
}

_NO_LEADING_SPACE_PUNCT = frozenset({",", ".", "?", "!", ";", ":", ")", "]", "}", "।", "॥", "॰"})
_NO_TRAILING_SPACE_PUNCT = frozenset({"(", "[", "{"})

DIALECT_NOTICE = (
    "Prototype dictionary-based translation. Kinnauri has multiple regional dialects "
    "(e.g., Lower Kinnauri, Upper Kinnauri, Pangi, Chitkuli) with varying vocabulary "
    "and grammar; unverified sentences are not grammatically inflected."
)


def normalize_language_name(language: str) -> str:
    """Validate and canonicalize a language name or ISO-like alias."""
    validate_non_empty_text(language, field_name="language")
    canonical = _LANGUAGE_ALIASES.get(language.strip().lower())
    if canonical is None:
        supported = ", ".join(SUPPORTED_LANGUAGES)
        raise ValueError(
            f"Unsupported language '{language}'. Supported languages: {supported}."
        )
    return canonical


@dataclass(slots=True)
class TranslationResult:
    """Structured result returned by ``KinnauriTranslator``."""

    source_text: str
    translated_text: str
    source_language: str
    target_language: str
    is_complete: bool
    matched_terms: dict[str, str] = field(default_factory=dict)
    missing_terms: list[str] = field(default_factory=list)
    is_prototype: bool = True
    message: str = ""
    dialect_note: str = DIALECT_NOTICE


def _is_punct_token(token: str) -> bool:
    """Return True if a token is a single punctuation symbol."""
    return len(token) == 1 and (
        is_punctuation_char(token) or token in DEVANAGARI_PUNCTUATION
    )


def _join_translated_tokens(tokens: list[str]) -> str:
    """Join translated word and punctuation tokens with natural spacing."""
    output: list[str] = []
    for token in tokens:
        if not output:
            output.append(token)
            continue
        prev = output[-1]
        if token in _NO_LEADING_SPACE_PUNCT or prev in _NO_TRAILING_SPACE_PUNCT:
            output[-1] = prev + token
        else:
            output.append(token)
    return " ".join(output)


class KinnauriTranslator:
    """Prototype dictionary-based translator for Kinnauri, Hindi, and English.

    The translator keeps the translation engine decoupled from the vocabulary
    dataset (``KinnauriDictionary``) so users can load custom JSON files or
    add verified vocabulary entries over time.
    """

    is_prototype: bool = True

    def __init__(self, dictionary: KinnauriDictionary | None = None) -> None:
        """Initialize the translator with an optional custom dictionary."""
        self.dictionary: KinnauriDictionary = (
            dictionary if dictionary is not None else KinnauriDictionary()
        )

    def _entry_terms(self, entry: VocabularyEntry, language: str) -> list[str]:
        """Return term strings in the given language for a dictionary entry."""
        if language == "kinnauri":
            return [entry.kinnauri]
        if language == "hindi":
            return entry.hindi
        if language == "english":
            return entry.english
        raise ValueError(f"Unsupported language '{language}'.")

    def _build_translation_map(
        self, source_language: str, target_language: str
    ) -> dict[str, str]:
        """Build a normalized lookup mapping from ``source_language`` to ``target_language``."""
        mapping: dict[str, str] = {}
        for entry in self.dictionary.entries:
            source_terms = self._entry_terms(entry, source_language)
            target_terms = self._entry_terms(entry, target_language)
            if not target_terms:
                continue
            preferred_target = target_terms[0]
            for src_term in source_terms:
                key = normalize_lookup_key(src_term)
                if key and key not in mapping:
                    mapping[key] = preferred_target
        return mapping

    def translate(
        self,
        text: str,
        source: str,
        target: str,
        *,
        keep_untranslated: bool = True,
    ) -> TranslationResult:
        """Translate text between Kinnauri, Hindi, and English using available vocabulary.

        Performs full-phrase lookup first, followed by greedy longest-phrase and
        word-level matching over tokenized input while preserving punctuation.

        Args:
            text: Input text to translate.
            source: Source language (``"kinnauri"``, ``"hindi"``, or ``"english"``).
            target: Target language (``"kinnauri"``, ``"hindi"``, or ``"english"``).
            keep_untranslated: If True, unknown terms appear bracketed as
                ``[term]`` in ``translated_text``; if False, unknown terms are
                rendered as ``[?]``.

        Returns:
            A ``TranslationResult`` containing the translated text, coverage
            diagnostics, missing terms, and prototype notice.

        Raises:
            TypeError: If ``text``, ``source``, or ``target`` is not a string.
            ValueError: If ``text`` is empty, a language is unsupported, or
                ``source`` and ``target`` are the same language.
        """
        validate_non_empty_text(text, field_name="text")
        src_lang = normalize_language_name(source)
        tgt_lang = normalize_language_name(target)
        if src_lang == tgt_lang:
            raise ValueError(
                f"Source and target languages must be different (both resolved to '{src_lang}')."
            )

        translation_map = self._build_translation_map(src_lang, tgt_lang)
        tokens = tokenize(text, keep_punctuation=True)
        if not tokens:
            raise ValueError("'text' must contain translatable words or characters.")

        matched_terms: dict[str, str] = {}
        missing_terms: list[str] = []
        output_tokens: list[str] = []

        # Greedy longest-match over token spans so multi-word phrases like
        # "खम्बी योड" or "how are you" match before individual words.
        max_phrase_len = max(
            (len(tokenize(key)) for key in translation_map),
            default=1,
        )

        index = 0
        total = len(tokens)
        while index < total:
            current = tokens[index]
            if _is_punct_token(current):
                output_tokens.append(current)
                index += 1
                continue

            matched = False
            span_limit = min(max_phrase_len, total - index)
            for span in range(span_limit, 0, -1):
                candidate_tokens = tokens[index : index + span]
                if any(_is_punct_token(tok) for tok in candidate_tokens):
                    continue
                candidate_phrase = " ".join(candidate_tokens)
                candidate_key = normalize_lookup_key(candidate_phrase)
                if candidate_key in translation_map:
                    translated = translation_map[candidate_key]
                    matched_terms[candidate_phrase] = translated
                    output_tokens.append(translated)
                    index += span
                    matched = True
                    break

            if not matched:
                if current not in missing_terms:
                    missing_terms.append(current)
                output_tokens.append(f"[{current}]" if keep_untranslated else "[?]")
                index += 1

        translated_text = _join_translated_tokens(output_tokens)
        is_complete = len(missing_terms) == 0

        if is_complete:
            message = (
                "Prototype dictionary translation succeeded using available "
                "verified vocabulary."
            )
        elif matched_terms:
            missing_preview = ", ".join(missing_terms)
            message = (
                "Partial prototype translation: no verified dictionary entry "
                f"found for: {missing_preview}. Add verified words with "
                "translator.add_vocabulary()."
            )
        else:
            missing_preview = ", ".join(missing_terms)
            message = (
                "Translation unavailable in current vocabulary for: "
                f"{missing_preview}. This is a prototype dictionary-based engine; "
                "add verified vocabulary with translator.add_vocabulary()."
            )

        return TranslationResult(
            source_text=text,
            translated_text=translated_text,
            source_language=src_lang,
            target_language=tgt_lang,
            is_complete=is_complete,
            matched_terms=matched_terms,
            missing_terms=missing_terms,
            is_prototype=True,
            message=message,
        )

    def kinnauri_to_hindi(self, text: str) -> TranslationResult:
        """Translate Kinnauri text into Hindi using available vocabulary."""
        return self.translate(text, source="kinnauri", target="hindi")

    def hindi_to_kinnauri(self, text: str) -> TranslationResult:
        """Translate Hindi text into Kinnauri using available vocabulary."""
        return self.translate(text, source="hindi", target="kinnauri")

    def kinnauri_to_english(self, text: str) -> TranslationResult:
        """Translate Kinnauri text into English using available vocabulary."""
        return self.translate(text, source="kinnauri", target="english")

    def english_to_kinnauri(self, text: str) -> TranslationResult:
        """Translate English text into Kinnauri using available vocabulary."""
        return self.translate(text, source="english", target="kinnauri")

    def add_vocabulary(
        self,
        kinnauri: str,
        hindi: str | list[str],
        english: str | list[str],
        *,
        transliteration: str = "",
        part_of_speech: str = "",
        dialect: str = "unspecified",
        notes: str = "",
        source: str = "user",
        verified: bool = False,
        overwrite: bool = False,
    ) -> VocabularyEntry:
        """Add a vocabulary entry directly to the underlying dictionary."""
        return self.dictionary.add_word(
            kinnauri=kinnauri,
            hindi=hindi,
            english=english,
            transliteration=transliteration,
            part_of_speech=part_of_speech,
            dialect=dialect,
            notes=notes,
            source=source,
            verified=verified,
            overwrite=overwrite,
        )

    def search_vocabulary(self, query: str) -> list[VocabularyEntry]:
        """Search the underlying dictionary for matching Kinnauri, Hindi, or English terms."""
        return self.dictionary.search(query)
