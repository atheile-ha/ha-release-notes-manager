import { describe, expect, it } from "vitest";
import adminHtml from "../../custom_components/release_notes_manager/release-notes.html?raw";

// Das Admin-Interface ist eine einzelne Datei mit großem Inline-Skript ohne Build.
// `new Function` übersetzt den Text nur, ohne ihn auszuführen: ein Tippfehler fiele sonst erst im Browser auf.
describe("release-notes.html", () => {
  const script = /<script>([\s\S]*?)<\/script>/.exec(adminHtml);

  it("enthält genau ein Inline-Skript, das sich übersetzen lässt", () => {
    expect(script).not.toBeNull();
    expect(adminHtml.match(/<script>/g)).toHaveLength(1);
    expect(() => new Function(script![1])).not.toThrow();
  });

  it("verwendet für Bedienelemente nur vorhandene Funktionen", () => {
    const body = script![1];
    const handlers = new Set([...adminHtml.matchAll(/\bon(?:click|input|change)="([a-zA-Z_]\w*)\(/g)].map((m) => m[1]));
    for (const name of handlers) {
      expect(body, `Funktion ${name} fehlt`).toMatch(new RegExp(`function ${name}\\b|(?:const|let) ${name}\\b`));
    }
  });
});

// Werte aus den Daten landen per innerHTML in Text, Attributen und on…="…"-Handlern.
describe("release-notes.html escaping", () => {
  const pick = (name: string): string => {
    const match = new RegExp(`function ${name}[(][^\\n]*\\n`).exec(adminHtml);
    if (!match) throw new Error(`function ${name} not found`);
    return match[0];
  };
  const helpers = new Function(`${pick("escInput")}${pick("esc")}${pick("jsArg")}return { esc, escInput, jsArg };`)() as {
    esc(v: unknown): string;
    escInput(v: unknown): string;
    jsArg(v: unknown): string;
  };

  it("escapes quotes so a value cannot leave an attribute", () => {
    expect(helpers.escInput(`" onfocus="alert(1)`)).toBe("&quot; onfocus=&quot;alert(1)");
    expect(helpers.escInput("<b>'&'</b>")).toBe("&lt;b&gt;&#39;&amp;&#39;&lt;/b&gt;");
    expect(helpers.esc("a\nb")).toBe("a<br>b");
  });

  it("turns handler arguments into JavaScript literals", () => {
    const decoded = (s: string): string =>
      s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
    const evil = `x');alert(1);//`;
    expect(new Function(`return ${decoded(helpers.jsArg(evil))};`)()).toBe(evil);
    expect(helpers.jsArg(42)).toBe("42");
  });

  it("loads and saves only over the websocket connection", () => {
    expect(adminHtml).not.toMatch(/\bfetch\(/);
    expect(adminHtml).not.toContain("/api/release_notes_manager");
  });
});
