import { describe, expect, it } from "vitest";
import { filterReleases, findCategory, newestReleaseId, summarize, toColorId } from "../src/logic";
import { categoryLabel, formatDate, languageOf, t } from "../src/i18n";
import type { Release } from "../src/types";

const release = (id: number, date: string, extra: Partial<Release> = {}): Release => ({
  id,
  version: `v${id}`,
  date,
  features: [],
  changes: [],
  knownIssues: [],
  ...extra,
});

describe("toColorId", () => {
  it("keeps color ids", () => {
    expect(toColorId("blue-dark")).toBe("blue-dark");
  });

  it("maps the classes stored up to v0.6.4", () => {
    expect(toColorId("bg-red-100 text-red-800")).toBe("red");
    expect(toColorId("bg-blue-200 text-blue-900")).toBe("blue-light");
    expect(toColorId("bg-blue-600 text-white")).toBe("blue-dark");
    expect(toColorId("bg-gray-800 text-white")).toBe("black");
    expect(toColorId("bg-gray-200 text-gray-800")).toBe("gray");
    expect(toColorId("bg-white text-gray-900 border border-gray-300")).toBe("white");
    expect(toColorId("bg-teal-500")).toBe("green");
    expect(toColorId("bg-rose-500")).toBe("pink");
  });

  it("falls back to gray", () => {
    expect(toColorId(undefined)).toBe("gray");
    expect(toColorId("something")).toBe("gray");
    expect(toColorId("bg-unknownhue-300")).toBe("gray");
  });
});

describe("findCategory", () => {
  it("uses general for items without category and the id for unknown ones", () => {
    const categories = [{ id: "general", label: "Allgemein", color: "gray" }];
    expect(findCategory(categories, undefined).label).toBe("Allgemein");
    expect(findCategory(categories, "gone")).toEqual({ id: "gone", label: "gone", color: "gray" });
  });
});

describe("newestReleaseId", () => {
  it("sorts by date, then by id", () => {
    expect(newestReleaseId([release(1, "2026-10-01"), release(2, "2026-09-01")])).toBe(1);
    expect(newestReleaseId([release(1, "2026-10-01"), release(2, "2026-10-01")])).toBe(2);
    expect(newestReleaseId([])).toBeNull();
  });
});

describe("filterReleases", () => {
  const releases = [
    release(1, "2026-10-01", { features: [{ id: 11, title: "Wallbox", category: "energy" }] }),
    release(2, "2026-09-01", { changes: [{ id: 21, title: "Heizkurve", category: "heating" }] }),
  ];

  it("searches case-insensitively", () => {
    expect(filterReleases(releases, "wallBOX", "all").map((r) => r.id)).toEqual([1]);
  });

  it("filters by the category of features and changes", () => {
    expect(filterReleases(releases, "", "heating").map((r) => r.id)).toEqual([2]);
    expect(filterReleases(releases, "", "all")).toHaveLength(2);
  });
});

describe("summarize", () => {
  it("counts issues resolved in this version as changes", () => {
    const r = release(1, "2026-10-01", {
      features: [{ id: 1, title: "a" }],
      changes: [{ id: 2, title: "b" }],
      knownIssues: [
        { id: 3, title: "open" },
        { id: 4, title: "fixed here", status: "resolved", resolvedInVersion: "v1" },
        { id: 5, title: "fixed elsewhere", status: "resolved", resolvedInVersion: "v0" },
      ],
    });
    expect(summarize(r)).toEqual({ features: 1, changes: 2, issues: 1 });
  });
});

describe("formatDate", () => {
  it("formats ISO dates per language", () => {
    expect(formatDate("2026-10-18", "de")).toBe("18.10.2026");
    expect(formatDate("2026-10-18", "en")).toBe("Oct 18, 2026");
    expect(formatDate("", "de")).toBe("");
    expect(formatDate("", "en")).toBe("");
  });

  it("follows the date format of the Home Assistant profile", () => {
    expect(formatDate("2026-10-18", "en", { date_format: "DMY" })).toBe("18/10/2026");
    expect(formatDate("2026-10-18", "en", { date_format: "MDY" })).toBe("10/18/2026");
    expect(formatDate("2026-10-18", "de", { date_format: "YMD" })).toBe("2026-10-18");
    expect(formatDate("2026-10-18", "en", { date_format: "language", language: "de" })).toBe("18.10.2026");
    // unknown language code and the "language" default fall back to the card language
    expect(formatDate("2026-10-18", "de", { date_format: "language", language: "zz-invalid-" })).toBe("18.10.2026");
    expect(formatDate("2026-10-18", "de", {})).toBe("18.10.2026");
  });
});

describe("languageOf", () => {
  it("uses German for de and English for everything else", () => {
    expect(languageOf("de")).toBe("de");
    expect(languageOf("de-AT")).toBe("de");
    expect(languageOf("en")).toBe("en");
    expect(languageOf("fr")).toBe("en");
    expect(languageOf(undefined)).toBe("en");
  });
});

describe("t", () => {
  it("fills in values", () => {
    expect(t("de", "loadMore", { count: 3 })).toBe("Weitere Releases laden (3 verbleibend)");
    expect(t("en", "loadMore", { count: 3 })).toBe("Load more releases (3 remaining)");
  });
});

describe("categoryLabel", () => {
  it("translates the default names and keeps everything else", () => {
    expect(categoryLabel("en", { id: "heating", label: "Heizung" })).toBe("Heating");
    expect(categoryLabel("de", { id: "heating", label: "Heating" })).toBe("Heizung");
    expect(categoryLabel("en", { id: "integration", label: "Integration / Addon" })).toBe("Integration / Add-on");
    expect(categoryLabel("en", { id: "heating", label: "Fußbodenheizung" })).toBe("Fußbodenheizung");
    expect(categoryLabel("en", { id: "custom_1", label: "Garten" })).toBe("Garten");
  });
});
