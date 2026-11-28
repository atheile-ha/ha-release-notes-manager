// Texts of the dashboard card in German and English. The language follows
// Home Assistant (hass.language): German for "de", English for everything else.
export type Lang = "de" | "en";

const TEXTS = {
  de: {
    defaultTitle: "Release Notes",
    showNewestOnly: "Nur neuestes Release anzeigen",
    search: "Suchen …",
    searchLabel: "Suchen",
    category: "Kategorie",
    allCategories: "Alle Kategorien",
    loadFailed: "Die Release Notes konnten nicht geladen werden.",
    retry: "Erneut versuchen",
    loading: "Lädt",
    noReleases: "Noch keine Releases vorhanden.",
    noMatches: "Keine Releases gefunden.",
    loadMore: "Weitere Releases laden ({count} verbleibend)",
    version: "Version {version}",
    current: "Aktuell",
    feature: "Feature",
    features: "Features",
    change: "Änderung",
    changes: "Änderungen",
    issue: "Fehler",
    issues: "Fehler",
    newFeatures: "Neue Features",
    changesAndFixes: "Änderungen / Bugfixes",
    knownIssues: "Bekannte Fehler",
    resolvedIn: "Gelöst in {version}",
  },
  en: {
    defaultTitle: "Release Notes",
    showNewestOnly: "Show newest release only",
    search: "Search …",
    searchLabel: "Search",
    category: "Category",
    allCategories: "All categories",
    loadFailed: "The release notes could not be loaded.",
    retry: "Try again",
    loading: "Loading",
    noReleases: "No releases yet.",
    noMatches: "No releases found.",
    loadMore: "Load more releases ({count} remaining)",
    version: "Version {version}",
    current: "Current",
    feature: "feature",
    features: "features",
    change: "change",
    changes: "changes",
    issue: "known issue",
    issues: "known issues",
    newFeatures: "New features",
    changesAndFixes: "Changes / bug fixes",
    knownIssues: "Known issues",
    resolvedIn: "Fixed in {version}",
  },
} as const;

export type TextKey = keyof (typeof TEXTS)["de"];

export function languageOf(code: string | undefined): Lang {
  return (code ?? "").toLowerCase().startsWith("de") ? "de" : "en";
}

export function t(lang: Lang, key: TextKey, values: Record<string, string | number> = {}): string {
  return TEXTS[lang][key].replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? ""));
}

// Categories created by the integration keep their id; the label is translated
// as long as it still has one of the two default names. Renamed or custom
// categories are shown as saved.
const DEFAULT_LABELS: Record<string, Record<Lang, string>> = {
  general: { de: "Allgemein", en: "General" },
  heating: { de: "Heizung", en: "Heating" },
  energy: { de: "Energie", en: "Energy" },
  automation: { de: "Automation", en: "Automation" },
  device: { de: "Gerät", en: "Device" },
  integration: { de: "Integration", en: "Integration" },
  ui: { de: "UI/UX", en: "UI/UX" },
  performance: { de: "Performance", en: "Performance" },
  security: { de: "Sicherheit", en: "Security" },
  bugfix: { de: "Bugfix", en: "Bug fix" },
  breaking: { de: "Breaking Change", en: "Breaking change" },
  update: { de: "Update", en: "Update" },
};
// The automatic update documentation names the integration category differently
const INTEGRATION_ADDON: Record<Lang, string> = { de: "Integration / Addon", en: "Integration / Add-on" };

export function categoryLabel(lang: Lang, category: { id: string; label: string }): string {
  const defaults = DEFAULT_LABELS[category.id];
  if (defaults && (category.label === defaults.de || category.label === defaults.en)) {
    return defaults[lang];
  }
  if (category.label === INTEGRATION_ADDON.de || category.label === INTEGRATION_ADDON.en) {
    return INTEGRATION_ADDON[lang];
  }
  return category.label;
}

// The date format the user chose in the Home Assistant profile (hass.locale)
export interface DateLocale {
  language?: string;
  date_format?: string;
}

// Locales Home Assistant uses for the fixed date orders of the profile setting
const ORDER_LOCALES: Record<string, string> = { DMY: "en-GB", MDY: "en-US", YMD: "sv-SE" };

// Without a profile setting: 2026-10-28 -> 28.10.2026 (de) / Oct 28, 2026 (en).
// With one, like Home Assistant: "language" uses the profile language, "system"
// the browser, DMY/MDY/YMD a numeric date in that order.
export function formatDate(date: string, lang: Lang, locale?: DateLocale): string {
  if (!date) {
    return "";
  }
  const [y, m, d] = date.split("-");
  const parsed = new Date(Date.UTC(Number(y), Number(m) - 1, Number(d)));
  if (Number.isNaN(parsed.getTime())) {
    return date;
  }
  const order = locale?.date_format ? ORDER_LOCALES[locale.date_format] : undefined;
  try {
    if (order) {
      return new Intl.DateTimeFormat(order, { year: "numeric", month: "2-digit", day: "2-digit", timeZone: "UTC" }).format(parsed);
    }
    if (locale?.date_format === "system") {
      return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" }).format(parsed);
    }
    if (locale?.date_format === "language" && locale.language) {
      return new Intl.DateTimeFormat(locale.language, { dateStyle: "medium", timeZone: "UTC" }).format(parsed);
    }
  } catch {
    // An unknown locale code falls through to the default below.
  }
  if (lang === "de") {
    return `${d}.${m}.${y}`;
  }
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "UTC" }).format(parsed);
}
