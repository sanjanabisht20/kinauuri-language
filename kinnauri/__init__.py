"""Kinnauri: Beginner-friendly Python library for Kinnauri language processing.

Provides Devanagari-aware text normalization and tokenization, a JSON-backed
Kinnauri-Hindi-English dictionary, a modular prototype translation engine, and a
simple command-line interface.
"""

from .dictionary import (
    DuplicateWordError,
    InvalidVocabularyError,
    KinnauriDictionary,
    KinnauriError,
    VocabularyEntry,
    WordNotFoundError,
)
from .tokenizer import extract_devanagari_tokens, tokenize, tokenize_sentences
from .translator import (
    DIALECT_NOTICE,
    SUPPORTED_LANGUAGES,
    KinnauriTranslator,
    TranslationResult,
)
from .utils import (
    clean_text,
    contains_devanagari,
    is_devanagari,
    normalize_text,
    normalize_unicode,
    strip_punctuation,
)

__version__ = "0.1.0"

__all__ = [
    "DIALECT_NOTICE",
    "SUPPORTED_LANGUAGES",
    "DuplicateWordError",
    "InvalidVocabularyError",
    "KinnauriDictionary",
    "KinnauriError",
    "KinnauriTranslator",
    "TranslationResult",
    "VocabularyEntry",
    "WordNotFoundError",
    "__version__",
    "clean_text",
    "contains_devanagari",
    "extract_devanagari_tokens",
    "is_devanagari",
    "normalize_text",
    "normalize_unicode",
    "strip_punctuation",
    "tokenize",
    "tokenize_sentences",
]
