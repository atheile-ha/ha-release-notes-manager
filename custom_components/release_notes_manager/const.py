"""Konstanten des Release Notes Managers."""

DOMAIN = "release_notes_manager"

# Wird nach jedem erfolgreichen Speichern mit der neuen Revision gesendet
# (Admin-Interface und Update-Tracker), damit Karte und Admin-Seite sofort
# neu laden.
SIGNAL_DATA_UPDATED = f"{DOMAIN}_data_updated"

# Dashboard-Karte: ein mit Vite gebautes Bundle, das im Repository liegt, damit
# HACS es ohne Node-Toolchain ausliefert. Eigener Pfad, damit es nicht mit den
# HTML-Seiten unter /release-notes kollidiert.
CARD_BUNDLE_FILENAME = "release-notes-card.js"
CARD_STATIC_URL_PATH = f"/{DOMAIN}_static/{CARD_BUNDLE_FILENAME}"

# Admin-Seite: ausgeliefert unter ADMIN_PAGE_URL, in der Seitenleiste als
# Panel unter /PANEL_URL_PATH (nur für Administratoren). Der Panel-Pfad darf
# nicht /release-notes lauten, sonst überdeckt die Frontend-Route die Seite.
ADMIN_PAGE_FILENAME = "release-notes.html"
ADMIN_PAGE_URL = f"/release-notes/{ADMIN_PAGE_FILENAME}"
PANEL_URL_PATH = "release-notes-manager"
PANEL_TITLE = "Release Notes"
PANEL_ICON = "mdi:note-text-outline"
