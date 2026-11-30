"""JSON-backed vocabulary dictionary for Kinnauri, Hindi, and English."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any, Literal

from .utils import normalize_lookup_key, normalize_text, validate_non_empty_text

SearchField = Literal["all", "kinnauri", "hindi", "english", "transliteration"]
MeaningLanguage = Literal["hindi", "english"]


class KinnauriError(Exception):
    """Base exception for all Kinnauri library errors."""


class DuplicateWordError(KinnauriError, ValueError):
    """Raised when attempting to add a Kinnauri word that already exists."""


class WordNotFoundError(KinnauriError, KeyError):
    """Raised when a requested Kinnauri word is not present in the dictionary."""


class InvalidVocabularyError(KinnauriError, ValueError):
    """Raised when vocabulary JSON data is malformed or missing required fields."""


def _normalize_meanings(
    value: str | list[str], field_name: str
) -> list[str]:
    """Validate and normalize a single meaning string or list of meanings."""
    if isinstance(value, str):
        raw_items = [value]
    elif isinstance(value, list):
        raw_items = value
    else:
        raise TypeError(
            f"'{field_name}' must be a string or a list of strings, "
            f"got {type(value).__name__}."
        )

    cleaned: list[str] = []
    seen_keys: set[str] = set()
    for item in raw_items:
        if not isinstance(item, str):
            raise TypeError(
                f"All items in '{field_name}' must be strings, "
                f"got {type(item).__name__}."
            )
        normalized = normalize_text(item)
        if not normalized:
            continue
        key = normalize_lookup_key(normalized)
        if key and key not in seen_keys:
            seen_keys.add(key)
            cleaned.append(normalized)

    if not cleaned:
        raise ValueError(
            f"'{field_name}' must contain at least one non-empty meaning."
        )
    return cleaned


@dataclass(slots=True)
class VocabularyEntry:
    """Represents a single Kinnauri vocabulary entry with Hindi and English meanings."""

    kinnauri: str
    hindi: list[str]
    english: list[str]
    transliteration: str = ""
    part_of_speech: str = ""
    dialect: str = "unspecified"
    notes: str = ""
    source: str = "user"
    verified: bool = False

    def __post_init__(self) -> None:
        validate_non_empty_text(self.kinnauri, field_name="kinnauri")
        self.kinnauri = normalize_text(self.kinnauri)
        self.hindi = _normalize_meanings(self.hindi, "hindi")
        self.english = _normalize_meanings(self.english, "english")
        self.transliteration = normalize_text(self.transliteration)
        self.part_of_speech = normalize_text(self.part_of_speech)
        self.dialect = normalize_text(self.dialect) or "unspecified"
        self.notes = normalize_text(self.notes)
        self.source = normalize_text(self.source) or "user"
        self.verified = bool(self.verified)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the vocabulary entry into a JSON-compatible dictionary."""
        return {
            "kinnauri": self.kinnauri,
            "transliteration": self.transliteration,
            "hindi": list(self.hindi),
            "english": list(self.english),
            "part_of_speech": self.part_of_speech,
            "dialect": self.dialect,
            "notes": self.notes,
            "source": self.source,
            "verified": self.verified,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VocabularyEntry:
        """Create a ``VocabularyEntry`` from a parsed JSON dictionary."""
        if not isinstance(data, dict):
            raise InvalidVocabularyError(
                f"Vocabulary entry must be a JSON object, got {type(data).__name__}."
            )

        for required in ("kinnauri", "hindi", "english"):
            if required not in data:
                raise InvalidVocabularyError(
                    f"Vocabulary entry is missing required field '{required}'."
                )

        try:
            return cls(
                kinnauri=data["kinnauri"],
                hindi=data["hindi"],
                english=data["english"],
                transliteration=data.get("transliteration", ""),
                part_of_speech=data.get("part_of_speech", ""),
                dialect=data.get("dialect", "unspecified"),
                notes=data.get("notes", ""),
                source=data.get("source", "unknown"),
                verified=data.get("verified", False),
            )
        except (TypeError, ValueError) as exc:
            raise InvalidVocabularyError(f"Invalid vocabulary entry: {exc}") from exc


@dataclass
class KinnauriDictionary:
    """Dictionary for storing, searching, and managing Kinnauri vocabulary.

    Vocabulary is stored separately from the engine in JSON format. By default,
    the dictionary loads the bundled sample verified vocabulary dataset.
    """

    vocab_path: str | Path | None = None
    load_default: bool = True
    _entries: dict[str, VocabularyEntry] = field(default_factory=dict, init=False, repr=False)
    _metadata: dict[str, Any] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        self._metadata = {
            "name": "Kinnauri Custom Vocabulary",
            "version": "0.1.0",
            "is_prototype_dataset": True,
            "script": "Devanagari",
        }
        if self.vocab_path is not None:
            self.load(self.vocab_path)
        elif self.load_default:
            self._load_bundled_dataset()

    def _load_bundled_dataset(self) -> None:
        """Load the default sample vocabulary bundled inside ``kinnauri/data``."""
        data_file = resources.files("kinnauri.data").joinpath("vocabulary.json")
        raw_text = data_file.read_text(encoding="utf-8")
        self._parse_and_load_json(raw_text, origin="bundled vocabulary.json")

    def _parse_and_load_json(self, raw_text: str, origin: str) -> None:
        """Parse JSON text and populate dictionary entries."""
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise InvalidVocabularyError(
                f"Failed to parse JSON from {origin}: {exc}"
            ) from exc

        if isinstance(payload, dict):
            if "entries" not in payload or not isinstance(payload["entries"], list):
                raise InvalidVocabularyError(
                    f"Vocabulary JSON object in {origin} must contain an 'entries' list."
                )
            metadata = payload.get("metadata", {})
            if isinstance(metadata, dict):
                self._metadata = dict(metadata)
            raw_entries = payload["entries"]
        elif isinstance(payload, list):
            raw_entries = payload
        else:
            raise InvalidVocabularyError(
                f"Vocabulary JSON in {origin} must be a list or an object with 'entries'."
            )

        loaded: dict[str, VocabularyEntry] = {}
        for item in raw_entries:
            entry = VocabularyEntry.from_dict(item)
            key = normalize_lookup_key(entry.kinnauri)
            if key in loaded:
                raise InvalidVocabularyError(
                    f"Duplicate Kinnauri word '{entry.kinnauri}' found in {origin}."
                )
            loaded[key] = entry

        self._entries = loaded

    @property
    def entries(self) -> list[VocabularyEntry]:
        """Return all vocabulary entries in insertion order."""
        return list(self._entries.values())

    @property
    def metadata(self) -> dict[str, Any]:
        """Return dataset metadata."""
        return dict(self._metadata)

    def __len__(self) -> int:
        return len(self._entries)

    def __contains__(self, kinnauri_word: object) -> bool:
        if not isinstance(kinnauri_word, str) or not kinnauri_word.strip():
            return False
        return normalize_lookup_key(kinnauri_word) in self._entries

    def add_word(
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
        """Add a new Kinnauri word with Hindi and English meanings.

        Args:
            kinnauri: Kinnauri word or phrase (typically in Devanagari script).
            hindi: Hindi meaning or list of Hindi meanings.
            english: English meaning or list of English meanings.
            transliteration: Optional Roman/phonetic transliteration.
            part_of_speech: Optional part-of-speech tag.
            dialect: Dialect tag (Kinnauri dialects vary by region).
            notes: Optional usage or grammatical notes.
            source: Attribution source for verification tracking.
            verified: Whether the entry has been linguistically verified.
            overwrite: If True, replace an existing entry with the same word.

        Returns:
            The created or updated ``VocabularyEntry``.

        Raises:
            DuplicateWordError: If the word exists and ``overwrite=False``.
            TypeError / ValueError: If required fields are invalid or empty.
        """
        entry = VocabularyEntry(
            kinnauri=kinnauri,
            hindi=hindi,
            english=english,
            transliteration=transliteration,
            part_of_speech=part_of_speech,
            dialect=dialect,
            notes=notes,
            source=source,
            verified=verified,
        )
        key = normalize_lookup_key(entry.kinnauri)
        if not key:
            raise ValueError(
                f"Kinnauri word '{kinnauri}' does not contain searchable characters."
            )

        if key in self._entries and not overwrite:
            existing = self._entries[key]
            raise DuplicateWordError(
                f"Kinnauri word '{existing.kinnauri}' already exists in the dictionary. "
                "Pass overwrite=True to update it."
            )

        self._entries[key] = entry
        return entry

    def remove_word(self, kinnauri: str) -> VocabularyEntry:
        """Remove a Kinnauri word from the dictionary and return it."""
        validate_non_empty_text(kinnauri, field_name="kinnauri")
        key = normalize_lookup_key(kinnauri)
        if key not in self._entries:
            raise WordNotFoundError(
                f"Cannot remove '{kinnauri}': word not found in dictionary."
            )
        return self._entries.pop(key)

    def get_entry(self, kinnauri: str) -> VocabularyEntry | None:
        """Return the ``VocabularyEntry`` for a Kinnauri word, or ``None`` if missing."""
        validate_non_empty_text(kinnauri, field_name="kinnauri")
        key = normalize_lookup_key(kinnauri)
        return self._entries.get(key)

    def lookup(self, kinnauri: str) -> VocabularyEntry:
        """Look up a Kinnauri word and return its ``VocabularyEntry``.

        Raises:
            WordNotFoundError: If the word is not present in the dictionary.
        """
        entry = self.get_entry(kinnauri)
        if entry is None:
            raise WordNotFoundError(
                f"No dictionary entry found for Kinnauri word '{kinnauri}'. "
                "You can add verified entries using dictionary.add_word()."
            )
        return entry

    def get_hindi_meaning(self, kinnauri: str) -> list[str]:
        """Return Hindi meaning(s) for a Kinnauri word."""
        return list(self.lookup(kinnauri).hindi)

    def get_english_meaning(self, kinnauri: str) -> list[str]:
        """Return English meaning(s) for a Kinnauri word."""
        return list(self.lookup(kinnauri).english)

    def search(
        self,
        query: str,
        *,
        field: SearchField = "all",
        exact: bool = False,
    ) -> list[VocabularyEntry]:
        """Search the dictionary across Kinnauri, Hindi, English, or transliteration.

        Exact matches are returned before partial substring matches.

        Args:
            query: Search query string.
            field: Which field to search (``"all"``, ``"kinnauri"``, ``"hindi"``,
                ``"english"``, or ``"transliteration"``).
            exact: If True, only return exact normalized matches.

        Returns:
            List of matching ``VocabularyEntry`` objects.

        Raises:
            ValueError: If ``query`` is empty or ``field`` is invalid.
        """
        validate_non_empty_text(query, field_name="query")
        if field not in ("all", "kinnauri", "hindi", "english", "transliteration"):
            raise ValueError(
                f"Invalid search field '{field}'. "
                "Choose one of: 'all', 'kinnauri', 'hindi', 'english', 'transliteration'."
            )

        query_key = normalize_lookup_key(query)
        if not query_key:
            raise ValueError("'query' must contain searchable characters.")

        exact_matches: list[VocabularyEntry] = []
        partial_matches: list[VocabularyEntry] = []

        for entry in self._entries.values():
            candidates = self._get_searchable_values(entry, field)
            candidate_keys = [normalize_lookup_key(val) for val in candidates if val]

            if any(ck == query_key for ck in candidate_keys):
                exact_matches.append(entry)
            elif not exact and any(query_key in ck for ck in candidate_keys):
                partial_matches.append(entry)

        return exact_matches + partial_matches

    @staticmethod
    def _get_searchable_values(
        entry: VocabularyEntry, field: SearchField
    ) -> list[str]:
        """Extract values from an entry for the specified search field."""
        if field == "kinnauri":
            return [entry.kinnauri]
        if field == "hindi":
            return entry.hindi
        if field == "english":
            return entry.english
        if field == "transliteration":
            return [entry.transliteration] if entry.transliteration else []
        values = [entry.kinnauri, *entry.hindi, *entry.english]
        if entry.transliteration:
            values.append(entry.transliteration)
        return values

    def find_by_meaning(
        self, query: str, language: MeaningLanguage
    ) -> list[VocabularyEntry]:
        """Find Kinnauri entries matching a Hindi or English meaning."""
        if language not in ("hindi", "english"):
            raise ValueError(
                f"Unsupported meaning language '{language}'. Choose 'hindi' or 'english'."
            )
        return self.search(query, field=language, exact=True)

    def list_words(self) -> list[str]:
        """Return all Kinnauri headwords currently stored in the dictionary."""
        return [entry.kinnauri for entry in self._entries.values()]

    def save(self, file_path: str | Path | None = None) -> Path:
        """Save the dictionary vocabulary to a UTF-8 JSON file.

        Args:
            file_path: Destination JSON file path. If omitted, uses ``self.vocab_path``.

        Returns:
            Resolved ``Path`` of the written file.

        Raises:
            ValueError: If no file path is provided and ``self.vocab_path`` is None.
        """
        target = Path(file_path) if file_path is not None else (
            Path(self.vocab_path) if self.vocab_path is not None else None
        )
        if target is None:
            raise ValueError(
                "No target file path specified for saving vocabulary. "
                "Provide a file_path argument or set vocab_path when creating the dictionary."
            )

        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "metadata": self._metadata,
            "entries": [entry.to_dict() for entry in self._entries.values()],
        }
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        self.vocab_path = target
        return target

    def load(self, file_path: str | Path) -> None:
        """Load vocabulary entries from a JSON file, replacing current entries.

        Args:
            file_path: Path to a vocabulary JSON file.

        Raises:
            FileNotFoundError: If ``file_path`` does not exist.
            InvalidVocabularyError: If the JSON file is invalid.
        """
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(
                f"Vocabulary file not found: '{path}'."
            )
        raw_text = path.read_text(encoding="utf-8")
        self._parse_and_load_json(raw_text, origin=str(path))
        self.vocab_path = path
