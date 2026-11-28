import { describe, expect, it } from "vitest";
import rawAdminHtml from "../../custom_components/release_notes_manager/release-notes.html?raw";

// Das Admin-Interface ist reines JavaScript ohne Build. Der Test liest den Übersetzungsblock zwischen den
// Markern aus der Datei und prüft ihn: gleiche Schlüssel und Platzhalter in beiden Sprachen, keine fehlenden Texte.
const adminHtml = rawAdminHtml.replace(/\r\n/g, "\n");
const block = /\/\/ <i18n>\n([\s\S]*?)\/\/ <\/i18n>/.exec(adminHtml);
if (!block) throw new Error("i18n block not found in release-notes.html");

interface Admin {
  I18N: Record<"de" | "en", Record<string, string>>;
  t(key: string, values?: Record<string, string | number>): string;
  catLabel(category: { id: string; label: string }): string;
  formatDate(date: string): string;
  setLang(lang: "de" | "en"): void;
  MONTHS_SHORT: Record<"de" | "en", string[]>;
  MONTHS_LONG: Record<"de" | "en", string[]>;
}

function load(browserLanguage = "en", storedPreference: string | null = null): Admin {
  const stubs = {
    localStorage: { getItem: () => storedPreference, setItem: () => undefined },
    navigator: { language: browserLanguage },
    document: {},
    haParentRoot: () => null,
    state: { categories: [] },
  };
  const factory = new Function(
    ...Object.keys(stubs),
    `${block![1]}\nreturn { I18N, t, catLabel, formatDate, MONTHS_SHORT, MONTHS_LONG, setLang(l) { LANG = l; } };`,
  );
  return factory(...Object.values(stubs)) as Admin;
}

const placeholders = (text: string): string[] => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe("admin translations", () => {
  const admin = load();

  it("have the same keys in German and English", () => {
    expect(Object.keys(admin.I18N.en).sort()).toEqual(Object.keys(admin.I18N.de).sort());
  });

  it("use the same placeholders in both languages", () => {
    for (const key of Object.keys(admin.I18N.de)) {
      expect(placeholders(admin.I18N.en[key]), key).toEqual(placeholders(admin.I18N.de[key]));
    }
  });

  it("have no empty texts", () => {
    for (const lang of ["de", "en"] as const) {
      for (const [key, text] of Object.entries(admin.I18N[lang])) {
        expect(text.trim(), `${lang}.${key}`).not.toBe("");
      }
    }
  });

  it("define every key the page uses", () => {
    const used = new Set<string>();
    for (const m of adminHtml.matchAll(/\bt\(\s*'(\w+)'/g)) used.add(m[1]);
    for (const m of adminHtml.matchAll(/\bt\([^()]*?\?\s*'(\w+)'\s*:\s*'(\w+)'/g)) {
      used.add(m[1]);
      used.add(m[2]);
    }
    for (const m of adminHtml.matchAll(/data-i18n(?:-placeholder|-label)?="(\w+)"/g)) used.add(m[1]);
    for (const m of adminHtml.matchAll(/(?:labelKey|STATS_GRAN_KEYS)[^\n]*?'(\w+)'/g)) used.add(m[1]);
    // Farbnamen werden zur Laufzeit aus "color_" und der Farb-ID gebildet, siehe unten
    used.delete("color_");
    for (const key of used) {
      expect(admin.I18N.de[key], key).toBeDefined();
    }
    expect(used.size).toBeGreaterThan(100);
  });

  it("cover every color and every statistics resolution", () => {
    for (const id of ["white", "gray", "black", "red", "orange", "yellow", "green", "blue-light", "blue-dark", "purple", "pink"]) {
      expect(admin.I18N.en[`color_${id}`], id).toBeDefined();
    }
    for (const key of ["granDay", "granWeek", "granMonth", "granYear"]) {
      expect(admin.I18N.en[key], key).toBeDefined();
    }
  });
});

describe("admin language", () => {
  it("follows the browser language and defaults to English", () => {
    expect(load("de-DE").t("settings")).toBe("Einstellungen");
    expect(load("en-US").t("settings")).toBe("Settings");
    expect(load("fr").t("settings")).toBe("Settings");
  });

  it("lets the stored preference win over the browser", () => {
    expect(load("de-DE", "en").t("settings")).toBe("Settings");
    expect(load("en-US", "de").t("settings")).toBe("Einstellungen");
  });

  it("fills in values", () => {
    const admin = load("en");
    expect(admin.t("loadMore", { count: 4 })).toBe("Load more releases (4 remaining)");
    admin.setLang("de");
    expect(admin.t("loadMore", { count: 4 })).toBe("Weitere Releases laden (4 verbleibend)");
  });

  it("falls back to the key for an unknown text", () => {
    expect(load("en").t("doesNotExist")).toBe("doesNotExist");
  });

  it("translates default categories only while they carry a default name", () => {
    const admin = load("en");
    expect(admin.catLabel({ id: "heating", label: "Heizung" })).toBe("Heating");
    expect(admin.catLabel({ id: "heating", label: "Fußbodenheizung" })).toBe("Fußbodenheizung");
    expect(admin.catLabel({ id: "integration", label: "Integration / Addon" })).toBe("Integration / Add-on");
    admin.setLang("de");
    expect(admin.catLabel({ id: "heating", label: "Heating" })).toBe("Heizung");
    expect(admin.catLabel({ id: "custom_1", label: "Garten" })).toBe("Garten");
  });

  it("formats dates per language", () => {
    const admin = load("en");
    expect(admin.formatDate("2026-10-28")).toBe("Oct 28, 2026");
    expect(admin.formatDate("")).toBe("");
    admin.setLang("de");
    expect(admin.formatDate("2026-10-28")).toBe("28.10.2026");
  });

  it("has twelve month names per language", () => {
    const admin = load();
    for (const lang of ["de", "en"] as const) {
      expect(admin.MONTHS_SHORT[lang]).toHaveLength(12);
      expect(admin.MONTHS_LONG[lang]).toHaveLength(12);
    }
  });
});
