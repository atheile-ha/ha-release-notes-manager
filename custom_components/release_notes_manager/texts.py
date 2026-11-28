"""Texts the backend writes into the stored data (default categories, update entries).

The language follows the Home Assistant language: German for "de", English for
everything else. The admin interface and the card translate their own labels.
"""
from __future__ import annotations

from typing import Any

DEFAULT_LANGUAGE = "en"

# (id, color, German label, English label)
DEFAULT_CATEGORIES: tuple[tuple[str, str, str, str], ...] = (
    ("general", "gray", "Allgemein", "General"),
    ("heating", "orange", "Heizung", "Heating"),
    ("energy", "green", "Energie", "Energy"),
    ("automation", "blue-dark", "Automation", "Automation"),
    ("device", "purple", "Gerät", "Device"),
    ("integration", "pink", "Integration", "Integration"),
    ("ui", "blue-light", "UI/UX", "UI/UX"),
    ("performance", "yellow", "Performance", "Performance"),
    ("security", "red", "Sicherheit", "Security"),
    ("bugfix", "green", "Bugfix", "Bug fix"),
    ("breaking", "pink", "Breaking Change", "Breaking change"),
)

TEXTS: dict[str, dict[str, str]] = {
    "de": {
        "category_update": "Update",
        "category_integration": "Integration / Addon",
        "install": "Neuinstallation {version}",
        "uninstall": "Deinstallation {version}",
        "notification_title": "Release Notes aktualisiert",
        "notification_message": "Release {version}:\n{lines}",
    },
    "en": {
        "category_update": "Update",
        "category_integration": "Integration / Add-on",
        "install": "New installation {version}",
        "uninstall": "Uninstalled {version}",
        "notification_title": "Release notes updated",
        "notification_message": "Release {version}:\n{lines}",
    },
}


def language_of(hass: Any) -> str:
    """Return "de" or "en" for the language configured in Home Assistant."""
    configured = getattr(getattr(hass, "config", None), "language", None)
    if isinstance(configured, str) and configured.lower().startswith("de"):
        return "de"
    return DEFAULT_LANGUAGE


def text(language: str, key: str, **values: Any) -> str:
    """Return the text for key in the given language, with values filled in."""
    return TEXTS.get(language, TEXTS[DEFAULT_LANGUAGE])[key].format(**values)


def default_categories(language: str) -> list[dict[str, str]]:
    """Return the categories a fresh installation starts with."""
    index = 2 if language == "de" else 3
    return [
        {"id": entry[0], "label": entry[index], "color": entry[1]}
        for entry in DEFAULT_CATEGORIES
    ]
