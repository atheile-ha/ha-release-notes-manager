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

## What's new in 0.9.0

- The admin page and the card are available in English and German. The language follows Home Assistant, and you can change it under **Settings → Language**.
- Entries created by the automatic update documentation and the default categories of new installations use the Home Assistant language too. Existing data stays as it is.
- Editing a release on a phone no longer squeezes the title field: title and category are stacked on small screens.
- README and changelog are now maintained in English only.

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

The admin page is served by the integration at:

```
http://<your-home-assistant>:8123/release-notes/release-notes.html
```

To open it from the sidebar, go to **Settings → Dashboards → Add dashboard → Webpage**, enter `/release-notes/release-notes.html` as the URL, and turn on **Show in sidebar**.

> **Note on access:** the admin page and its REST API (`/api/release_notes_manager/data`) do not require a login, because a dashboard iframe cannot send a token. Anyone who can reach your Home Assistant URL can read and change the release notes. Do not expose Home Assistant to the internet without a protected proxy or VPN in front of it. The dashboard card is not affected: it loads its data over the authenticated websocket connection.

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
- Several events close together are collected into one notification.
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
- **Websocket:** `release_notes_manager/data` returns releases and categories, and `release_notes_manager/subscribe` tells the card after every save. Both need a logged-in user.
- **REST API:** `GET` and `POST /api/release_notes_manager/data` for the admin page, and `GET /api/release_notes_manager/version` for the version check.
- **Versions:** the backend and the admin page each have their own version number, which only changes when that part changes. The package version in `manifest.json` is raised with every release, and the card uses it.

## Troubleshooting

**The card or the admin page shows an old version.** Both reload themselves after an update. If the Companion app reports that the card was not found, close the app completely and open it again. In a browser, a hard reload (`Ctrl` + `Shift` + `R`) helps.

**404 when opening the admin page.** Check that the URL is `/release-notes/release-notes.html` and that `release_notes_manager:` is in `configuration.yaml`. The old `/local/release-notes/...` address stopped working with version 0.5.0.

**Saving does not work.** Look at **Settings → System → Logs** and search for `release_notes_manager`. To test the API, run this in the browser console (F12):

```js
fetch('/api/release_notes_manager/data').then(r => r.json()).then(console.log)
```

For more detailed logs, add this to `configuration.yaml`:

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

The Python tests (version scheme, update tracking, consistency of versions and brand images) run with `pip install -r requirements-test.txt` and `python -m pytest` in the repository root. GitHub Actions runs both test suites on every push and checks that the committed bundle is current.

## Support

Questions and bug reports are welcome in [GitHub Issues](https://github.com/atheile-ha/ha-release-notes-manager/issues).

## License

MIT, see [LICENSE](LICENSE).

---

**Version:** 0.9.1  
**Repository:** https://github.com/atheile-ha/ha-release-notes-manager
