"""Texte, die das Backend in die gespeicherten Daten schreibt (Deutsch/Englisch)."""
from types import SimpleNamespace
from unittest.mock import MagicMock


def hass_with(language):
    return SimpleNamespace(config=SimpleNamespace(language=language))


def test_language_follows_home_assistant(load_module):
    texts = load_module("texts")
    assert texts.language_of(hass_with("de")) == "de"
    assert texts.language_of(hass_with("de-AT")) == "de"
    assert texts.language_of(hass_with("en")) == "en"
    assert texts.language_of(hass_with("fr")) == "en"
    assert texts.language_of(hass_with(None)) == "en"
    # Platzhalter ohne echte Sprache (Tests, fehlende Konfiguration) fallen auf Englisch zurück
    assert texts.language_of(MagicMock()) == "en"


def test_default_categories_exist_in_both_languages(load_module):
    texts = load_module("texts")
    de, en = texts.default_categories("de"), texts.default_categories("en")
    assert [c["id"] for c in de] == [c["id"] for c in en]
    assert [c["color"] for c in de] == [c["color"] for c in en]
    assert de[0]["label"] == "Allgemein" and en[0]["label"] == "General"


def test_every_text_key_exists_in_both_languages(load_module):
    texts = load_module("texts")
    assert set(texts.TEXTS["de"]) == set(texts.TEXTS["en"])


def test_update_entries_are_translated(load_module):
    texts = load_module("texts")
    assert texts.text("de", "install", version="1.2") == "Neuinstallation 1.2"
    assert texts.text("en", "install", version="1.2") == "New installation 1.2"
    assert texts.text("en", "uninstall", version="1.2") == "Uninstalled 1.2"


def test_new_storage_uses_the_home_assistant_language(load_module):
    storage = load_module("storage").ReleaseNotesStorage
    assert storage(hass_with("de"))._get_default_categories()[0]["label"] == "Allgemein"
    assert storage(hass_with("en"))._get_default_categories()[0]["label"] == "General"
