"""Provide indic-lite transliteration and accent layers for the serving path."""

from __future__ import annotations

import gzip
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import cmudict

from batch.text_normalize import normalize as base_normalize

_DEFAULT_DATA = Path(__file__).resolve().parent / "data"
DATA = Path(os.getenv("ARSENAL_TRANSIT_DATA", str(_DEFAULT_DATA)))


def _data_dir() -> Path:
    path = Path(os.getenv("ARSENAL_TRANSIT_DATA", str(_DEFAULT_DATA)))
    return path if path.exists() else _DEFAULT_DATA

MODES = ("original", "indic-lite", "indic", "indian-accent", "indian-accent-hybrid")
ACCENTS = ("none", "indian-accent", "indian-accent-hybrid")
DEFAULT_ACCENT = "none"

_PROTECTED_RE = re.compile(
    r"(https?://\S+|www\.\S+|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"
    r"|[₹$€£¥]\s*\d[\d,]*(?:\.\d+)?"
    r"|\d[\d,]*(?:\.\d+)?\s*(?:sq\.?\s*ft\.?|square\s+feet|square\s+foot)"
    r"|\b[A-Z]{2,}\b|\d[\d,]*(?:\.\d+)?)"
)
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
_MIN_CONF = 2.0
_FILL_MIN = 5.0
_LITE_FILL_MIN = 5.1
_CMU = cmudict.dict()
_FOREIGN = {"TH", "DH", "Z", "ZH", "V", "AE", "OW", "OY", "AW", "AO", "ER", "EY"}
_KEEP_ENGLISH = {
    "a", "an", "the", "in", "on", "to", "of", "for", "and", "or", "we",
    "you", "your", "is", "it", "that", "this", "here", "from", "are",
    "be", "by", "at", "as", "but", "not", "so", "if", "they", "he",
    "she", "his", "her", "its", "our",
}


@lru_cache(maxsize=8)
def _load_gz(name: str) -> dict:
    with gzip.open(_data_dir() / name, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def reload() -> None:
    for value in list(globals().values()):
        clear = getattr(value, "cache_clear", None)
        if callable(clear):
            clear()


@lru_cache(maxsize=8)
def _english() -> set:
    return set(_load_gz("english.json.gz")["words"])


@lru_cache(maxsize=8)
def _maps(lang: str) -> tuple[dict, dict]:
    return _load_gz(f"names_{lang}.json.gz"), _load_gz(f"full_{lang}.json.gz")


@lru_cache(maxsize=8)
def _accent(lang: str) -> dict:
    return _load_gz(f"accent_{lang}.json.gz")


@lru_cache(maxsize=8)
def _hybrid(lang: str) -> dict:
    return _load_gz(f"hybrid_{lang}.json.gz")


def _map_lang(lang: str) -> str:
    if lang in ("hi", "mr"):
        return lang
    return os.getenv("ARSENAL_TRANSIT_LANG", "hi")


@lru_cache(maxsize=20000)
def _accent_critical(word: str) -> bool:
    if word in _KEEP_ENGLISH:
        return False
    pron = _CMU.get(word)
    if not pron:
        return False
    phones = {phone.rstrip("0123456789") for phone in pron[0]}
    return bool(phones & _FOREIGN)


@lru_cache(maxsize=20000)
def _hybrid_lookup_bypass(word: str, lang: str) -> tuple[str | None, str]:
    map_lang = _map_lang(lang)
    names, full = _maps(map_lang)
    entry = _accent(map_lang).get(word)
    if entry:
        return entry["native"], entry.get("source", "curated")
    entry = full.get(word)
    if entry and entry.get("confidence", 0) >= 20.0:
        return entry["native"], "aksharantar"
    entry = _hybrid(map_lang).get(word)
    if entry:
        return entry["native"], entry.get("source", "indicxlit")
    return None, "unchanged"


@lru_cache(maxsize=20000)
def _hybrid_lookup(word: str, lang: str) -> tuple[str | None, str]:
    map_lang = _map_lang(lang)
    if word not in _maps(map_lang)[0] and not _accent_critical(word):
        return None, "unchanged"
    return _hybrid_lookup_bypass(word, lang)


@lru_cache(maxsize=20000)
def _lookup(word: str, lang: str, mode: str) -> str | None:
    map_lang = _map_lang(lang)
    names, full = _maps(map_lang)
    entry = names.get(word)
    if entry and entry.get("confidence", 0) >= _MIN_CONF:
        return entry["native"]
    if mode == "indic-lite" and word in _english():
        return None
    entry = full.get(word)
    if entry and entry.get("confidence", 0) >= _MIN_CONF:
        return entry["native"]
    fill = _load_gz(f"indicxlit_fill_{map_lang}.json.gz")
    min_fill = _LITE_FILL_MIN if mode == "indic-lite" else _FILL_MIN
    entry = fill.get(word)
    if entry and entry.get("confidence", 0) >= min_fill:
        return entry["native"]
    return None


def normalize_with_details(
    text: str,
    lang: str = "en",
    mode: str = "original",
    already_normalized: bool = False,
) -> tuple[str, list[dict]]:
    if mode not in MODES:
        raise ValueError(f"unsupported mode: {mode}")
    if mode == "original":
        if already_normalized:
            return text, []
        return base_normalize(text, lang), []

    def protect(match: re.Match[str]) -> str:
        if already_normalized:
            return match.group(0)
        return base_normalize(match.group(0), lang)

    masked = _PROTECTED_RE.sub(protect, text)
    result = masked if already_normalized else base_normalize(masked, lang)
    details: list[dict] = []

    def token_repl(match: re.Match[str]) -> str:
        word = match.group(0)
        key = word.lower()
        if len(key) < 2:
            return word
        if mode == "indian-accent":
            replacement, source = _accent_lookup(key, lang)
            details.append({"word": word, "out": replacement or word, "source": source})
            return replacement or word
        replacement = _lookup(key, lang, mode)
        return replacement if replacement else word

    if mode == "indian-accent-hybrid":
        matches = list(_TOKEN_RE.finditer(result))
        decisions = [_hybrid_lookup(match.group(0).lower(), lang) for match in matches]
        index = 0
        while index < len(decisions):
            if decisions[index][0] is not None:
                index += 1
                continue
            end = index
            while end < len(decisions) and decisions[end][0] is None:
                end += 1
            if end - index == 1:
                key = matches[index].group(0).lower()
                decisions[index] = _hybrid_lookup_bypass(key, lang)
            index = end
        pieces: list[str] = []
        position = 0
        for match, (replacement, source) in zip(matches, decisions):
            word = match.group(0)
            pieces.append(result[position:match.start()])
            pieces.append(replacement or word)
            details.append({"word": word, "out": replacement or word, "source": source})
            position = match.end()
        pieces.append(result[position:])
        result = "".join(pieces)
    else:
        result = _TOKEN_RE.sub(token_repl, result)
    return result, details


def _accent_lookup(word: str, lang: str) -> tuple[str | None, str]:
    entry = _accent(_map_lang(lang)).get(word)
    if entry is None:
        return None, "unchanged"
    return entry["native"], entry["source"]


def normalize_for_accent(
    text: str,
    lang: str = "en",
    accent: str = "none",
    already_normalized: bool = False,
) -> tuple[str, list[dict]]:
    if accent not in ACCENTS:
        raise ValueError(f"unsupported accent: {accent}")
    result, details = normalize_with_details(
        text, lang, "indic-lite", already_normalized=already_normalized
    )
    if accent == "none":
        return result, details
    accented, extra = normalize_with_details(
        result, lang, accent, already_normalized=True
    )
    return accented, details + extra


@lru_cache(maxsize=20000)
def transliterate_spoken(text: str, lang: str, accent: str = "none") -> str:
    if accent not in ACCENTS:
        raise ValueError(f"unsupported accent: {accent}")
    return normalize_for_accent(
        text, lang, accent, already_normalized=True
    )[0]


def prewarm() -> None:
    _english()
    for lang in ("hi", "mr"):
        _maps(lang)
        _accent(lang)
        _hybrid(lang)
        _load_gz(f"indicxlit_fill_{lang}.json.gz")
