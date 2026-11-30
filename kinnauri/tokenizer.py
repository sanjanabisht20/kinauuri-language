"""Devanagari-aware tokenization utilities for Kinnauri language text."""

from __future__ import annotations

import re

from .utils import (
    DEVANAGARI_PUNCTUATION,
    contains_devanagari,
    is_punctuation_char,
    normalize_text,
    validate_text,
)

# Match Devanagari words (keeping base letters, dependent vowel signs/matras,
# anusvara, chandrabindu, visarga, nukta, virama/halant, and Devanagari digits
# together, while excluding Devanagari punctuation such as danda '।' and '॥'),
# ASCII/Latin alphanumeric words (with optional internal apostrophes/hyphens),
# or single punctuation marks.
_TOKEN_PATTERN = re.compile(
    r"[\u0900-\u0963\u0966-\u096F\u0971-\u097F]+"
    r"|[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*"
    r"|[^\s]",
    flags=re.UNICODE,
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[।॥.!?])\s+")


def tokenize(
    text: str,
    *,
    keep_punctuation: bool = False,
    lowercase_latin: bool = False,
) -> list[str]:
    """Split text into word (and optionally punctuation) tokens.

    Unlike naive ``\\w+`` regexes in Python—which split Devanagari words at
    combining vowel signs (matras) and halant—this tokenizer keeps complete
    Devanagari words intact.

    Args:
        text: Input Kinnauri, Hindi, English, or mixed-script text.
        keep_punctuation: If True, punctuation marks (e.g., ``।``, ``?``, ``,``)
            are included as separate tokens. Defaults to False.
        lowercase_latin: If True, lowercase Latin-script tokens while leaving
            Devanagari tokens untouched.

    Returns:
        List of extracted tokens. Returns ``[]`` for empty or whitespace-only text.

    Raises:
        TypeError: If ``text`` is not a ``str``.
    """
    validate_text(text)
    normalized = normalize_text(text, lowercase_latin=lowercase_latin)
    if not normalized:
        return []

    raw_tokens = _TOKEN_PATTERN.findall(normalized)
    if keep_punctuation:
        return raw_tokens

    return [
        token
        for token in raw_tokens
        if not (
            len(token) == 1
            and (is_punctuation_char(token) or token in DEVANAGARI_PUNCTUATION)
        )
    ]


def tokenize_sentences(text: str) -> list[str]:
    """Split text into cleaned sentences using Devanagari and Latin sentence delimiters.

    Handles Devanagari danda (``।``), double danda (``॥``), ``.``, ``?``, and ``!``.

    Args:
        text: Input text.

    Returns:
        List of non-empty normalized sentence strings.
    """
    validate_text(text)
    normalized = normalize_text(text)
    if not normalized:
        return []

    parts = _SENTENCE_SPLIT_RE.split(normalized)
    return [part.strip() for part in parts if part.strip()]


def extract_devanagari_tokens(text: str) -> list[str]:
    """Return only tokens containing Devanagari script characters.

    Args:
        text: Input text (possibly mixed Devanagari and Latin).

    Returns:
        List of Devanagari word tokens.
    """
    return [token for token in tokenize(text) if contains_devanagari(token)]
