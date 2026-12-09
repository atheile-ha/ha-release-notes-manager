"""Tests mit einem echten Home Assistant (pytest-homeassistant-custom-component).

Laufen nur unter Linux/macOS (Home Assistant läuft nicht unter Windows) und
getrennt von tests/, das Home Assistant durch Platzhalter ersetzt:

    pip install -r requirements-test-ha.txt
    python -m pytest tests_ha
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Custom integrations in jedem Test laden dürfen."""
    return
