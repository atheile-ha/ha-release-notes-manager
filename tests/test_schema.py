"""Prüfung der Daten, die das Admin-Interface speichert."""
import pytest
import voluptuous as vol


@pytest.fixture
def schema(load_module):
    return load_module("schema")


def valid_data():
    return {
        "releases": [
            {
                "id": 1730000000000,
                "version": "2026.10.1",
                "name": "",
                "date": "2026-10-28",
                "features": [{"id": 1, "title": "A", "details": "", "category": "general"}],
                "changes": [],
                "knownIssues": [{"id": 2, "title": "B", "status": "open", "inheritedFrom": True}],
                "comments": "",
            }
        ],
        "knownIssues": [],
        "categories": [{"id": "general", "label": "Allgemein", "color": "gray"}],
        "settings": {"autoUpdateDocs": True, "versionScheme": "calver", "versionPrefill": False},
        "lastUpdate": "2026-10-28T12:00:00.000Z",
    }


def test_accepts_the_data_of_the_admin_interface(schema):
    assert schema.DATA_SCHEMA(valid_data())["releases"][0]["version"] == "2026.10.1"


def test_keeps_unknown_fields_and_drops_the_revision(schema):
    data = valid_data()
    data["future"] = {"x": 1}
    data["revision"] = 99
    result = schema.DATA_SCHEMA(data)
    assert result["future"] == {"x": 1}
    assert "revision" not in result


def test_numeric_text_ids_become_numbers(schema):
    data = valid_data()
    data["releases"][0]["id"] = "1730000000000"
    assert schema.DATA_SCHEMA(data)["releases"][0]["id"] == 1730000000000


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(releases="nope"),
        lambda d: d["releases"][0].update(id="1);alert(1)//"),
        lambda d: d["releases"][0]["features"][0].update(title=123),
        lambda d: d["releases"][0]["features"][0].update(title="x" * 501),
        lambda d: d["releases"][0]["knownIssues"][0].update(status="maybe"),
        lambda d: d["settings"].update(versionScheme="other"),
        lambda d: d["categories"][0].update(id=None),
    ],
)
def test_rejects_wrong_types_and_sizes(schema, change):
    data = valid_data()
    change(data)
    with pytest.raises(vol.Invalid):
        schema.DATA_SCHEMA(data)
