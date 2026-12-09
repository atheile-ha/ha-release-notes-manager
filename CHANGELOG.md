# Changelog - Release Notes Manager

## [0.10.0] - 2026-12-09

### ⚠️ Breaking changes

**Admin page only for administrators, inside Home Assistant**
- The admin page now uses the logged-in Home Assistant connection and needs an administrator account. Opened directly in a browser tab, it only shows a hint
- It is added to the sidebar automatically as **Release Notes**. A webpage dashboard you created for it yourself can be removed
- The REST API (`/api/release_notes_manager/data` and `/api/release_notes_manager/version`) was removed

**Import from versions before 0.5.0 removed**
- The old file `www/release_data.json` is no longer imported. If you upgrade from such an old version, install 0.9.1 first

### 🔒 Security

- Closed a gap through which anyone who could reach Home Assistant could read and change the release notes and inject code into the admin page
- Saved data is checked for type and size

### 🎉 New features

**Faster update documentation**
- Finished updates are written after 15 seconds without further changes (at most 60 seconds) instead of after up to 5 minutes. Several updates close together still end up in one notification
- A removed integration is recorded just as fast. If its entity is still registered (e.g. while the integration reloads), the integration waits up to 5 minutes

**No more overwritten entries**
- If the automatic update documentation writes while the admin page is open, the admin page reloads and keeps both changes

### 🐛 Bugfix

- Automatically created releases use the date in the Home Assistant time zone

### 🔧 Technical

- Less load: only real version changes of update entities are processed, and the card no longer reloads every 10 minutes
- The admin page shows the package version; separate backend and admin versions were dropped

---

## [0.9.1] - 2026-12-03

### 🐛 Bugfix

**Devices with several update entities**
- If a device has more than one update entity (e.g. Synology DSM since Home Assistant 2026.12), automatic entries are now titled "Device - Entity" so they can be told apart; devices with a single update entity keep the plain device name

### 🔧 Technical

- Backend version: v0.9.1
- Admin version: v0.9.0 (unchanged)
- Card: unchanged

---

## [0.9.0] - 2026-11-28

### 🎉 New features

**Admin interface and card in English and German**
- The language follows Home Assistant; in the admin interface it can also be set manually under **Settings → Language**
- Entries from the automatic update documentation, notifications and the default categories of new installations use the Home Assistant language as well; existing data stays unchanged

**README and changelog in English**
- From now on they are maintained in English only; the README was revised

### 🐛 Bugfix

**Editing a release on a phone**
- The title field was so narrow that typing was almost impossible; title and category are now stacked on small screens

### 🔧 Technical

- Backend version: v0.9.0
- Admin version: v0.9.0
- Card: translation, bundle rebuilt

---

## [0.8.2] - 2026-10-28

### 🐛 Bugfix

**Home Assistant's check (hassfest) failed**
- `manifest.json`: keys in the required order (domain, name, then alphabetical)
- The integration now declares a `CONFIG_SCHEMA` (no configuration parameters, `release_notes_manager:` in `configuration.yaml` is still enough)

### 🔧 Technical

- Backend version: v0.8.2 (`__init__.py`)
- Admin version: v0.8.1 (unchanged)
- Card: unchanged

---

## [0.8.1] - 2026-10-28

### 🐛 Bugfixes

**Statistics dialog**
- The "Day" resolution could not be selected for long periods; it is now available for up to about four years
- The selection rows no longer jump to another column when switching
- Removed the duplicate "Auto" resolution; the default is now "Week"
- Categories are collapsed by default and all active; the selection only appears once expanded
- New switch on the bug chart: "All bugs in the period" or "Open at the end of the period"

### 🔧 Technical

- Backend version: v0.8.0 (unchanged)
- Admin version: v0.8.1 (`release-notes.html`)
- Card: unchanged

---

## [0.8.0] - 2026-10-28

### 🎉 New features

**Statistics dialog in the admin interface**
- New "Statistics" button next to "Categories" shows releases, features, changes, new bugs and the number of open bugs over time
- Selectable period (3 months to all) and resolution (auto, day, week, month, year), shown as stacked bars or lines
- Filter by one or more categories, summary tiles, tooltip on hover and an expandable table of values

**Configurable version scheme**
- Settings → Version scheme: `YYYY.MM.NN` (as before, default) or `xx.yy.zz` (major.minor.patch)
- The scheme also applies to the automatic update documentation: `YYYY.MM.NN` keeps counting within the month, `xx.yy.zz` raises minor and resets patch to 0
- Switch "Pre-fill new releases with the next number" (`YYYY.MM.NN` only, off by default)
- If an entered version does not match the pattern, only a hint appears; saving is still possible

**New logo**
- Replaces the Home Assistant symbol in the admin interface and dashboard card, plus tab icon, README banner and brand images for Home Assistant and HACS (from Home Assistant 2026.3)

### 🔧 Technical

- Backend version: v0.8.0 (`update_tracker.py`, `storage.py`, new `versioning.py`)
- Admin version: v0.8.0 (`release-notes.html`)
- Card: logo replaces the Home Assistant symbol, bundle rebuilt
- New settings `versionScheme` and `versionPrefill`; existing installations behave as before

---

## [0.7.0] - 2026-10-21

### ⚠️ Breaking changes

**Widget page removed - replace the iframe card with the dashboard card**
- `release-notes-widget.html` no longer exists; an existing iframe card shows a 404 error after the update
- Replace it with:
  ```yaml
  type: custom:release-notes-card
  ```
- The settings area of the old widget (auto-collapse slider) is gone; the time is now set with the card's `auto_collapse` option

### 🎉 New features

**New design with light and dark mode**
- The admin interface and card use the theme variables of Home Assistant instead of fixed colors
- The card follows the active Home Assistant theme directly. The admin interface adopts it in "Automatic" mode (the page runs same-origin in the iframe) and uses the system setting outside Home Assistant; it can also be switched to light or dark under **Settings → Appearance**
- The category color picker opens directly below the category in the dialog instead of as a popup

### 🔒 Security

- The whole integration directory (including the Python sources) used to be reachable under `/release-notes/`; now only `release-notes.html` is served
- The card reads over the authenticated websocket connection instead of the open REST API

### 🔧 Technical

- Migration: stored color classes are mapped to color IDs by hue when loading (including backend defaults such as `bg-teal-500`, unknown values → gray); the admin interface saves the conversion once, the card only converts for display. Default categories and update tracker categories now use color IDs
- New: `websocket.py` (`release_notes_manager/data`, `release_notes_manager/subscribe`), `const.py`, `frontend/` (Lit + TypeScript + Vite, tests with vitest); the built bundle `custom_components/release_notes_manager/frontend/release-notes-card.js` is committed
- `manifest.json`: `after_dependencies` for `frontend`, `http`, `websocket_api`
- Backend version: v0.7.0 (`__init__.py`, `api.py`, `storage.py`, `update_tracker.py`, `websocket.py`)
- Admin version: v0.7.0 (`release-notes.html`)
- Widget version: gone (`release-notes-widget.html` removed, replaced by the card)

---

## [0.6.4] - 2026-08-19

### 🐛 Bugfix

**Admin/Widget: open known issues were randomly dropped when creating a new release**
- The global list of open known issues (from which `createNewRelease()` takes its suggestions) was replaced by the saved release's own `knownIssues` list on every save, no matter whether the newest release or an old one (for example for a small correction) was saved
- Saving an older release again could therefore reset the global list to its state at that time and remove an issue that was still correctly listed as open in all releases in between and after
- On save, the global list is now rebuilt from all releases (per issue ID the latest state by date) instead of being overwritten by the last saved release's list; affected existing data heals itself the next time any release is saved

### 🔧 Technical

- Backend version: v0.6.3 (unchanged)
- Admin version: v0.6.1 (`release-notes.html`)
- Widget version: v0.5.4 (`release-notes-widget.html`)

---

## [0.6.3] - 2026-08-16

### 🐛 Bugfix

**Update tracker: duplicate entries for one and the same update**
- The tracker used two separate queues with two independent timers (live detection 5 min / Home Assistant start detection 2 min). Because the version cache is deliberately only updated on write, the same version change could end up in both queues and be documented twice - typically for updates that need a restart: on boot the newly created entity reports the change as `state_changed`, and shortly after it is found again by the baseline comparison
- Likewise, an update entity that briefly became `unavailable` could put the same change into the same queue several times - this created two entries but only **one** notification
- There is now only **one** queue, keyed by entity ID: at most one event is pending per entity, and the timer is moved up to the earlier deadline

**Update tracker: false "uninstalled" entries for integrations that load late**
- If an integration (for example managed through HACS) had not loaded yet at `EVENT_HOMEASSISTANT_STARTED`, it was documented as uninstalled
- Before writing, each pending event is now checked against the current state: an entity that is back discards the uninstall message, and a version that changed again in the meantime discards the outdated entry

**Additional protection against duplicates**
- Before creating an entry, the tracker checks whether an identical entry (title, details, category) already exists in the target release - if so, it is skipped, but the version cache is still updated so the same event is not detected again and again
- Notification IDs are now accurate to the millisecond; two notifications within the same second used to overwrite each other

### 🔧 Technical

- Backend version: v0.6.3 (`update_tracker.py`)
- Admin version: v0.6.0 (unchanged)
- Widget version: v0.5.3 (unchanged)

---

## [0.6.2] - 2026-08-13

### 🐛 Bugfix

**Update tracker: open known issues were not carried over into automatically created releases**
- When a release is created manually in the admin dashboard, open known issues are carried over as suggestions - this was missing when the update tracker itself created a new daily release
- Automatically created releases now also take over all open (unresolved) known issues, marked as carried over (`inheritedFrom`), like `createNewRelease()` in the admin dashboard
- Only applies when a release is newly created; if an existing daily release is reused, its `knownIssues` list stays unchanged

### 🔧 Technical

- Backend version: v0.6.2 (`update_tracker.py`)
- Admin version: v0.6.0 (unchanged)
- Widget version: v0.5.3 (unchanged)

---

## [0.6.1] - 2026-08-13

### 🐛 Bugfix

**Update tracker: false "Update" entries on the first run for integrations without an immediate data fetch**
- For some integrations `installed_version` is not known yet at `EVENT_HOMEASSISTANT_STARTED` (`None`) because the first data fetch is still pending. The baseline took over this `None` value; as soon as the integration reported its real value shortly after, that was wrongly documented as a finished update (`"? → ..."`)
- A change from "not yet known" to the first real value no longer creates an entry; it only updates the cache silently - like the baseline itself

### 🔧 Technical

- Backend version: v0.6.1 (`update_tracker.py`)
- Admin version: v0.6.0 (unchanged)
- Widget version: v0.5.3 (unchanged)

---

## [0.6.0] - 2026-08-13

### 🎉 New features

**Automatic update documentation through Home Assistant update entities**
- Watches all `update.*` entities of the instance and automatically adds an entry `"[old version] → [new version]"` in the "Update" category when an update finishes
- Update entities that appear or disappear (integration/add-on installed or uninstalled) are documented as well (category "Integration / Addon")
- Detection is based on a persisted version cache instead of the plain on/off transition, so updates that require a Home Assistant restart are detected reliably
- Collects several events (5 minutes during normal operation, 2 minutes after Home Assistant start for updates that need a restart) into one notification
- The first run after activation only takes a silent baseline, without creating old entries for components installed long ago
- New settings section in the admin dashboard (⚙️ Settings) to turn the feature on or off (default: on)
- Versions of newly created daily releases follow a running counter per month (`YYYY.M.N`)

### 🔧 Technical

- New module `update_tracker.py`
- Admin version: v0.6.0 (settings toggle)
- Backend version: v0.6.0 (update tracker, storage settings default)
- Widget version: v0.5.3 (unchanged)

---

## [0.5.5] - 2026-08-13

### 🎉 New features

**Admin: reorder entries within a section by drag and drop**
- An entry can now also be dropped onto another entry in the same section to place it before or after it (instead of only switching between "New features" and "Changes/bug fixes")
- Whether it is inserted before or after the target depends on whether you release in the upper or lower half of the target card; a blue line shows the insert position while dragging
- Also works across sections: dropping onto a specific card in the other section positions the entry there instead of always inserting it at the top

### 🔧 Technical

- Admin version: v0.5.5 (drag and drop reordering)
- Backend version: v0.5.2 (unchanged)
- Widget version: v0.5.3 (unchanged)

---

## [0.5.4] - 2026-08-13

### 🎉 New features

**Admin: drag and drop between "New features" and "Changes/bug fixes"**
- Entries in the release edit form can be moved between the two sections with the drag handle (⠿), without deleting and recreating them
- The target section is highlighted while dragging

### 🔧 Technical

- Admin version: v0.5.4 (drag and drop)
- Backend version: v0.5.2 (unchanged)
- Widget version: v0.5.3 (unchanged)

---

## [0.5.3] - 2026-08-12

### 🎉 New features

**Admin: settings popup with export / import**
- New "🔧 Settings" button in the admin interface between "Categories" and "+ New release" opens a popup with a "💾 Data" section
- Export downloads the current data (releases, known issues, categories) as a JSON file
- Import reads a JSON file and, after confirmation, replaces the current data completely
- Only available in the admin interface, not in the widget
- The settings popup is deliberately extensible so that further settings (for example appearance, access) can be added as their own sections

### 🐛 Bugfixes

**Version tracking of backend/admin/widget decoupled**
- The `/api/release_notes_manager/version` endpoint only returned a single version number against which both the admin and the widget dashboard were compared - although they are versioned independently. As a result the widget and backend versions never matched, which triggered an unnecessary reload of the whole dashboard on every new browser/device (`window.parent.location.reload()`).
- The endpoint now returns `{"backend": ..., "admin": ..., "widget": ...}`; each dashboard only compares its own version.
- Title, meta tag and version footer of both dashboards are now derived from one JS constant each instead of being hard-coded in several places (the admin meta tag still said "0.5.0", the widget title still "v0.3.0").

**Admin: line breaks in edit fields**
- When reopening a release for editing, multi-line detail texts showed a literal `<br>` instead of real line breaks. Cause: the `esc()` function for the read view turns `\n` into `<br>` and was wrongly also used to fill the input fields. A new function `escInput()` (without the `<br>` conversion) is now used for all `value` attributes and `<textarea>` contents.

### 🔧 Technical

- Backend version: v0.5.2 (version API reworked)
- Admin version: v0.5.3 (version check fix, line break fix, export/import)
- Widget version: v0.5.3 (version check fix)
- `hacs.json`: minimum Home Assistant version corrected to 2024.7.0 (was 2023.1.0 - `StaticPathConfig`/`async_register_static_paths`, used since v0.5.0, only exist from Home Assistant 2024.7)
- `storage.py`: removed a dead cache leftover from `async_save()`
- `INFO.md` removed: it was lost in a merge accident in the v0.5.1 history (the README has linked to nothing since then) and mostly duplicated the README anyway. Its contents (usage, troubleshooting) moved into README.md; `hacs.json` gets `"render_readme": true` instead, so HACS shows the README rather than the info.md that HACS 2.0 hardly uses anymore

---

## [0.5.2] - 2026-01-03

### 🐛 Bugfixes

**Widget: missing fixes added**
- Badge count in the widget corrected: resolved known issues are now counted
- Line breaks in the widget now work correctly

**Note:** these fixes were only in the admin interface in v0.5.1, not in the widget.

### 🔧 Technical

- Widget version: v0.5.2
- Backend version: v0.5.1 (unchanged)
- Admin version: v0.5.1 (unchanged)

---

## [0.5.1] - 2026-01-02

### 🎉 New features

**Auto-reload on updates**
- The widget and admin interface check the backend version automatically
- On a version mismatch: automatic reload (once)
- No more manual cache busting needed
- localStorage prevents reload loops

### 🐛 Bugfixes

**Line breaks in text fields**
- Descriptions, changelogs and known issues now show line breaks correctly
- The `esc()` function converts `\n` → `<br>`
- Affects: admin interface and dashboard widget

**Resolved issues in the badge count**
- Resolved known issues are now counted in the changes badge
- Before: only explicit "changes" were counted
- Now: changes + issues resolved in this version
- Example: 3 changes + 2 resolved bugs = badge "5 changes"

### 🔧 Technical

- API endpoint added: `GET /api/release_notes_manager/version`
- Auto-reload JavaScript in widget and admin
- `esc()` function extended: `.replace(/\n/g,'<br>')`
- `getSummaryBadges()` counts resolved issues
- Frontend version: v0.5.1
- Backend version: v0.5.1

---

## [0.5.0] - 2026-01-02

### 🎯 Major changes

**HA storage migration**
- Data is stored in `.storage/release_notes_manager`
- Automatic migration of v0.4.0 data on first start
- Rollback safety: old data is kept as `.migrated`

**Frontend serving modernized**
- Assets are served directly from the integration
- No more copying to `/config/www/`
- New URLs: `/release-notes/` instead of `/local/release-notes/`

**API modernized**
- GET endpoint: `/api/release_notes_manager/data` - load data
- POST endpoint: `/api/release_notes_manager/data` - save data
- Only official Home Assistant APIs are used

### ✅ Features retained

All 11 features from v0.4.0 fully retained:
- Search and filtering
- Categories and status
- Known issues tracking
- Dark mode, responsive design
- Auto-reload, changelog view
- Badge system, import/export
- Backup functions
- Multi-language (DE)

### 🐛 Bugfixes

**Critical: cache bug fixed**
- The cache prevented the migration on first start
- Symptom: HA storage stayed empty (0 releases)
- Fix: cache system removed (HA storage is fast enough)
- The migration is now guaranteed to run

**HTML versions corrected**
- Meta tags updated to v0.5.0
- Footer shows the correct versions
- Admin: "Backend v0.5.0 | Frontend v0.5.0"
- Widget: "Backend v0.5.0 | Widget v0.5.0"

**API endpoint added**
- v0.5.0 (initial) only had a POST endpoint
- The GET endpoint was missing → the HTML could not load data
- Fix: GET + POST combined in one endpoint

### ⚠️ Breaking changes

**Dashboard URLs changed:**
```yaml
# OLD (v0.4.0):
url: /local/release-notes/release-notes-widget.html?

# NEW (v0.5.0):
url: /release-notes/release-notes-widget.html?
```

**Data storage:**
- OLD: `/config/www/release_data.json`
- NEW: `/config/.storage/release_notes_manager`

**Automatic migration:**
- Happens on first start after the update
- The old file is kept as `.migrated`
- No data loss possible

### 📊 Tested with

- Home Assistant 2025.12.5
- Migration from v0.4.0 with 37+ releases
- HACS installation
- Manual installation

---

## [0.4.0] - 2025-12-XX

### Features
- 11 new features
- UI improvements
- Performance optimizations
- Complete admin interface
- Dashboard widget
