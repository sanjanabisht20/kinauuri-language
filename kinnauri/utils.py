"""Text normalization, cleaning, and script utilities for Kinnauri text."""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

DEVANAGARI_START = 0x0900
DEVANAGARI_END = 0x097F
DEVANAGARI_PUNCTUATION = frozenset({"।", "॥", "॰"})
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_WHITESPACE_RE = re.compile(r"\s+")

NormalizationForm = Literal["NFC", "NFD", "NFKC", "NFKD"]


def validate_text(text: str, field_name: str = "text") -> str:
    """Validate that an input value is a string.

    Args:
        text: Value to validate.
        field_name: Parameter name used in error messages.

    Returns:
        The original string if valid.

    Raises:
        TypeError: If ``text`` is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(
            f"Expected '{field_name}' to be a string (str), got {type(text).__name__}."
        )
    return text


def validate_non_empty_text(text: str, field_name: str = "text") -> str:
    """Validate that an input value is a non-empty string after stripping.

    Args:
        text: Value to validate.
        field_name: Parameter name used in error messages.

    Returns:
        The string if valid.

    Raises:
        TypeError: If ``text`` is not a ``str``.
        ValueError: If ``text`` is empty or whitespace-only.
    """
    validate_text(text, field_name=field_name)
    if not text.strip():
        raise ValueError(f"'{field_name}' cannot be empty or whitespace-only.")
    return text


def normalize_unicode(text: str, form: NormalizationForm = "NFC") -> str:
    """Normalize Unicode representation of text (defaults to NFC).

    NFC normalization ensures composed Devanagari characters (for example,
    base consonants + nukta or accented characters) are represented consistently.

    Args:
        text: Input string.
        form: Unicode normalization form (``"NFC"``, ``"NFD"``, ``"NFKC"``, ``"NFKD"``).

    Returns:
        Unicode-normalized string.

    Raises:
        TypeError: If ``text`` is not a string.
        ValueError: If ``form`` is not a supported Unicode normalization form.
    """
    validate_text(text)
    if form not in ("NFC", "NFD", "NFKC", "NFKD"):
        raise ValueError(
            f"Unsupported normalization form '{form}'. "
            "Choose one of: 'NFC', 'NFD', 'NFKC', 'NFKD'."
        )
    return unicodedata.normalize(form, text)


def is_punctuation_char(char: str) -> bool:
    """Return True if a single character is Unicode or Devanagari punctuation."""
    if not char:
        return False
    return char in DEVANAGARI_PUNCTUATION or unicodedata.category(char).startswith("P")


def strip_punctuation(text: str) -> str:
    """Remove ASCII, Unicode, and Devanagari punctuation characters from text.

    Args:
        text: Input text.

    Returns:
        Text with punctuation removed and outer whitespace stripped.
    """
    validate_text(text)
    cleaned = "".join(" " if is_punctuation_char(ch) else ch for ch in text)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def clean_text(
    text: str,
    *,
    lowercase_latin: bool = False,
    strip_zero_width: bool = True,
) -> str:
    """Clean extra whitespace and invisible characters from text.

    Args:
        text: Input string.
        lowercase_latin: If True, convert ASCII/Latin characters to lowercase
            while leaving Devanagari text unchanged.
        strip_zero_width: If True, remove zero-width spaces and BOM characters.

    Returns:
        Cleaned string with collapsed single spaces.
    """
    validate_text(text)
    result = _ZERO_WIDTH_RE.sub("", text) if strip_zero_width else text
    result = _WHITESPACE_RE.sub(" ", result).strip()
    if lowercase_latin:
        result = result.lower()
    return result


def normalize_text(
    text: str,
    *,
    form: NormalizationForm = "NFC",
    lowercase_latin: bool = False,
    remove_punctuation: bool = False,
    strip_zero_width: bool = True,
) -> str:
    """Normalize Unicode, clean whitespace, and optionally strip punctuation.

    Args:
        text: Input string (Devanagari, Hindi, English, or mixed).
        form: Unicode normalization form. Defaults to ``"NFC"``.
        lowercase_latin: If True, lowercase Latin letters.
        remove_punctuation: If True, strip punctuation characters.
        strip_zero_width: If True, strip zero-width/BOM characters.

    Returns:
        Normalized text string.
    """
    normalized = normalize_unicode(text, form=form)
    cleaned = clean_text(
        normalized,
        lowercase_latin=lowercase_latin,
        strip_zero_width=strip_zero_width,
    )
    if remove_punctuation:
        cleaned = strip_punctuation(cleaned)
    return cleaned


def normalize_lookup_key(text: str) -> str:
    """Normalize a word or phrase into a canonical key for dictionary lookups."""
    return normalize_text(
        text,
        lowercase_latin=True,
        remove_punctuation=True,
    )


def is_devanagari_char(char: str) -> bool:
    """Return True if ``char`` falls in the Unicode Devanagari block (U+0900..U+097F)."""
    if len(char) != 1:
        return False
    code_point = ord(char)
    return DEVANAGARI_START <= code_point <= DEVANAGARI_END


def contains_devanagari(text: str) -> bool:
    """Return True if ``text`` contains at least one Devanagari script character."""
    validate_text(text)
    return any(
        is_devanagari_char(ch) and ch not in DEVANAGARI_PUNCTUATION for ch in text
    )


def is_devanagari(text: str) -> bool:
    """Return True if ``text`` is non-empty and written entirely in Devanagari script.

    Whitespace and punctuation characters are ignored when checking script purity.
    """
    validate_text(text)
    has_devanagari_letter = False
    for ch in normalize_unicode(text):
        if ch.isspace() or is_punctuation_char(ch):
            continue
        if not is_devanagari_char(ch):
            return False
        has_devanagari_letter = True
    return has_devanagari_letter
