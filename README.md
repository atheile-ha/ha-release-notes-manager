![Release Notes Manager](https://raw.githubusercontent.com/atheile-ha/ha-release-notes-manager/main/assets/readme-icon.png)

# Release Notes Manager

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Keep a changelog for your own Home Assistant setup: what you changed, which problems are still open and which updates were installed. You write the entries in an admin page, and a dashboard card shows the latest ones.

This is an unofficial integration and is not affiliated with the Home Assistant project.

## What it does

- **Releases** with a version, an optional name, a date, new features and changes, each sorted into categories you define.
- **Known issues** you document once and carry over into every new release until you mark them as fixed.
- **Update documentation** that runs by itself: when an `update.*` entity finishes an update, or an integration or add-on is installed or removed, an entry appears in the day's release.
- **Dashboard card** (`custom:release-notes-card`) with search, category filter and collapsible releases. It refreshes as soon as something is saved.
- **Statistics** for releases, features, changes and open bugs over time, filterable by category.
- **Admin page** with drag and drop between features and changes, light and dark mode, export and import as JSON.
- **English and German.** Both the admin page and the card follow your Home Assistant language, and the admin page can be switched manually.

## What's new in 0.10.0

- **Breaking:** the admin page is now in the sidebar as **Release Notes** and only works inside Home Assistant for administrators. The unprotected REST API was removed.
- Finished updates are documented after about 15 seconds instead of up to 5 minutes.
- Entries from the automatic update documentation are no longer overwritten when you save in the admin page at the same time.

Full history: [CHANGELOG.md](CHANGELOG.md)

## Requirements

Home Assistant 2024.7.0 or newer. [HACS](https://hacs.xyz) is optional but makes updates easier.

## Installation

### With HACS

1. Open HACS, then the menu (⋮) in the top right, then **Custom repositories**.
2. Add `https://github.com/atheile-ha/ha-release-notes-manager` with the type **Integration**.
3. Download **Release Notes Manager** and restart Home Assistant.

### Manually

1. Copy `custom_components/release_notes_manager` into `/config/custom_components/`.
2. Restart Home Assistant.

## Setup

Add this line to `configuration.yaml` and restart Home Assistant. The integration has no other options.

```yaml
release_notes_manager:
```

### Dashboard card

After the restart, the card is listed as **Release Notes** in the card picker. In YAML:

```yaml
type: custom:release-notes-card
# all options are optional
title: Release Notes   # heading of the card
count: 1               # releases shown when the card opens (1-50)
auto_collapse: 30      # seconds of inactivity before the card folds back to the latest release (0 = never)
```

### Admin page

After the restart, the admin page appears in the sidebar as **Release Notes**. Only administrators see it and can load or save data. It uses the logged-in Home Assistant connection, so it does not work when opened directly in a browser tab.

## Using it

### Create a release

1. Open the admin page and click **+ New release**.
2. Enter the version, an optional name and the date.
3. Add features, changes and known issues. Drag the handle (⠿) to reorder entries or to move them between features and changes.
4. Click **Save**.

### Track known issues

Add them in the **Known issues** section of a release. Open issues are carried over into every new release. When one is fixed, click **✓ Fixed**, optionally add the version and a short description. It then appears under changes in that release.

### Categories

Click **Categories** to add, rename or delete categories. Click the label of a category to change its color.

### Automatic update documentation

This is on by default and needs no configuration.

- When an `update.*` entity finishes an update, an entry like `1.2.0 → 1.3.0` is added to the category **Update** in today's release. If there is no release for today yet, one is created.
- Newly added or removed `update.*` entities are recorded as **New installation** or **Uninstalled** in the category **Integration / Add-on**.
- Entries are written about 15 seconds after the last change (at most 60 seconds), so several updates close together are collected into one notification. After a restart, the check runs 2 minutes after Home Assistant has started.
- The first time the feature runs it only takes stock of what is installed. It does not create entries for software you already have.
- Each event is checked again against the current state before it is written, so a restart or a briefly unavailable entity does not produce duplicates or false entries.

You can turn it off under **Settings → Automatic update documentation**.

### Settings

- **Appearance:** automatic (follows the Home Assistant theme), light or dark.
- **Language:** automatic (follows Home Assistant), German or English.
- **Version scheme:** `YYYY.MM.NN` (year, month, running number) or `xx.yy.zz` (major.minor.patch). It also applies to releases created by the automatic update documentation. With `YYYY.MM.NN` you can have new releases pre-filled with the next number.
- **Data:** export all data as JSON or restore it from a file.

## How it works

- **Storage:** the data lives in Home Assistant's own storage (`/config/.storage/release_notes_manager`) and is included in Home Assistant backups.
- **Card:** a single bundle that Home Assistant loads into every dashboard. Its URL contains the package version, a file hash and the start time of Home Assistant, so browsers and the Companion app pick up a new version after an update.
- **Websocket:** `release_notes_manager/data` returns releases and categories, and `release_notes_manager/subscribe` reports every save. Both need a logged-in user. `release_notes_manager/admin/load` and `release_notes_manager/admin/save` need an administrator. Saving is rejected if the data changed in the meantime, so no entries are overwritten.

## Troubleshooting

**The card shows an old version.** If the Companion app reports that the card was not found, close the app completely and open it again. In a browser, a hard reload (`Ctrl` + `Shift` + `R`) helps.

**The admin page is missing from the sidebar or shows a hint instead of releases.** Check that `release_notes_manager:` is in `configuration.yaml` and that you are logged in as an administrator. Open the page from the sidebar, not in a separate browser tab.

**Saving does not work.** Look at **Settings → System → Logs** and search for `release_notes_manager`. For more detailed logs, add this to `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.release_notes_manager: debug
```

## Development

The card is written in TypeScript with Lit and built with Vite into `custom_components/release_notes_manager/frontend/release-notes-card.js`. The bundle is committed so HACS can ship it without Node. After changing anything in `frontend/src`, rebuild it and commit the result:

```bash
cd frontend
npm install
npm run typecheck && npm test && npm run build
```

The Python tests run with `pip install -r requirements-test.txt` and `python -m pytest` in the repository root. The tests in `tests_ha/` start a real Home Assistant and need Linux or macOS: `pip install -r requirements-test-ha.txt` and `python -m pytest tests_ha`. GitHub Actions runs all test suites on every push and checks that the committed bundle is current.

## Support

Questions and bug reports are welcome in [GitHub Issues](https://github.com/atheile-ha/ha-release-notes-manager/issues).

## License

MIT, see [LICENSE](LICENSE).

---

**Version:** 0.10.0  
**Repository:** https://github.com/atheile-ha/ha-release-notes-manager
