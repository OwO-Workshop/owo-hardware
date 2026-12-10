import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { PartInspector } from "../src/viewer/part-inspector.js";
import { resolveSceneThemeColors } from "../src/viewer/scene-3d.js";
import { applySemanticPillState } from "../src/hardware-ui/pill-state.js";

const WEB_ROOT = path.resolve(import.meta.dirname, "..");

function readWebFile(relPath: string): string {
  return readFileSync(path.join(WEB_ROOT, relPath), "utf8");
}

function createMinimalDoc() {
  const createEl = (tag: string): any => {
    const el: any = {
      tagName: tag.toUpperCase(),
      className: "",
      textContent: "",
      children: [] as any[],
      attributes: new Map<string, string>(),
      get firstChild() {
        return this.children[0] ?? null;
      },
      appendChild(child: any) {
        this.children.push(child);
        return child;
      },
      removeChild(child: any) {
        const idx = this.children.indexOf(child);
        if (idx >= 0) this.children.splice(idx, 1);
        return child;
      },
      setAttribute(name: string, value: string) {
        this.attributes.set(name, value);
        if (name === "class") this.className = value;
      },
      getAttribute(name: string) {
        return this.attributes.get(name) ?? null;
      },
      ownerDocument: null as any,
    };
    el.ownerDocument = doc;
    return el;
  };
  const doc = { createElement: createEl };
  return doc;
}

describe("UI standardization — P0/P1/P2 contracts (#282)", () => {
  it("part-inspector DOM classes match viewer-shell.css selectors with zero stale .part-inspector-* rules", () => {
    const css = readWebFile("src/viewer/viewer-shell.css");
    expect(css).not.toMatch(/\.part-inspector-(title|list|empty)/);
    expect(css).toContain(".owo-viewer-inspector .viewer-inspector-title");
    expect(css).toContain(".owo-viewer-inspector .viewer-inspector-fields");
    expect(css).toContain(".owo-viewer-inspector .viewer-inspector-fields dt");
    expect(css).toContain(".owo-viewer-inspector .viewer-inspector-fields dd");
    expect(css).toContain(".owo-viewer-inspector .viewer-inspector-empty");

    const inspector = new PartInspector();
    inspector.loadManifest({
      components: [
        {
          object_name: "u1_esp32",
          display_name: "ESP32-S3-WROOM-1",
          designator: "U1",
          mpn: "ESP32-S3-WROOM-1-N16R8",
          subsystem: "mcu",
          category: "ic",
          value: "16MB Flash / 8MB PSRAM",
          bbox_size_mm: [18, 25.5, 3.1],
        },
      ],
    });
    const doc = createMinimalDoc();
    const container = doc.createElement("aside");

    inspector.renderInspectorPanel(container, null);
    expect(container.children[0]?.className).toBe("viewer-inspector-empty");

    inspector.renderInspectorPanel(container, "u1_esp32");
    expect(container.children[0]?.className).toBe("viewer-inspector-title");
    expect(container.children[1]?.className).toBe("viewer-inspector-fields");
  });

  it("viewer-shell groups blowoutSelectEl, factorRangeEl, and factorLabelEl inside one .owo-viewer-field cluster", () => {
    const shellSource = readWebFile("src/viewer/viewer-shell.ts");
    expect(shellSource).toContain('const blowoutField = this.wrapField("Blowout", this.blowoutSelectEl);');
    expect(shellSource).toContain("blowoutField.appendChild(this.factorRangeEl);");
    expect(shellSource).toContain("blowoutField.appendChild(this.factorLabelEl);");
  });

  it("scene-3d resolves dark (owo_brass) and light (slate_light) theme colors from CSS custom properties", () => {
    const darkStyle = {
      getPropertyValue(prop: string): string {
        const map: Record<string, string> = {
          "--owo-bg-window": "#101113",
          "--owo-bg-panel": "#17191d",
          "--owo-border-subtle": "#262930",
          "--owo-accent-primary": "#c8a86b",
        };
        return map[prop] ?? "";
      },
    };
    const lightStyle = {
      getPropertyValue(prop: string): string {
        const map: Record<string, string> = {
          "--owo-bg-window": "#f8fafc",
          "--owo-bg-panel": "#f1f5f9",
          "--owo-border-subtle": "#cbd5e1",
          "--owo-accent-primary": "#2563eb",
        };
        return map[prop] ?? "";
      },
    };

    const dark = resolveSceneThemeColors(darkStyle);
    expect(dark.background).toBe("#101113");
    expect(dark.ground).toBe("#17191d");
    expect(dark.gridCenter).toBe("#262930");
    expect(dark.selectionEmissive).toBe("#c8a86b");

    const light = resolveSceneThemeColors(lightStyle);
    expect(light.background).toBe("#f8fafc");
    expect(light.ground).toBe("#f1f5f9");
    expect(light.gridCenter).toBe("#cbd5e1");
    expect(light.selectionEmissive).toBe("#2563eb");

    const fallback = resolveSceneThemeColors(null);
    expect(fallback.background).toBe("#101113");
    expect(fallback.selectionEmissive).toBe("#c8a86b");
  });

  it("applySemanticPillState toggles canonical owo-pill--* classes cleanly without leaking prior states", () => {
    const classes = new Set<string>(["owo-pill", "owo-pill--working"]);
    const el = {
      classList: {
        add: (...items: string[]) => items.forEach((c) => classes.add(c)),
        remove: (...items: string[]) => items.forEach((c) => classes.delete(c)),
        contains: (item: string) => classes.has(item),
      },
    };

    applySemanticPillState(el, "happy");
    expect(classes.has("owo-pill")).toBe(true);
    expect(classes.has("owo-pill--happy")).toBe(true);
    expect(classes.has("owo-pill--working")).toBe(false);

    applySemanticPillState(el, "alert");
    expect(classes.has("owo-pill--alert")).toBe(true);
    expect(classes.has("owo-pill--happy")).toBe(false);

    applySemanticPillState(el, null);
    expect(classes.has("owo-pill--alert")).toBe(false);
    expect(classes.has("owo-pill")).toBe(true);
  });

  it("hardware-ui.html and index.html use canonical full-bleed .owo-topbar, top-right product badge, #56D364 accent, and .owo-textarea", () => {
    const hwHtml = readWebFile("hardware-ui.html");
    expect(hwHtml).toContain('class="owo-topbar hw-header"');
    expect(hwHtml).toContain('class="owo-topbar-actions"');
    expect(hwHtml).toContain('value="#56D364"');
    expect(hwHtml).not.toContain('value="#22C55E"');
    expect(hwHtml).toMatch(/id="terminal-card-lines"[^>]*class="owo-textarea"/);

    const indexHtml = readWebFile("index.html");
    expect(indexHtml).toContain('class="owo-topbar topbar"');
    expect(indexHtml).toContain('class="owo-topbar-actions topbar-actions"');
    expect(indexHtml).toContain('class="owo-product-badge"');
  });

  it("styles.css and viewer-shell.css satisfy layout, hidden, range accent, and split-mode floor contracts", () => {
    const stylesCss = readWebFile("src/styles.css");
    expect(stylesCss).toContain("grid-template-columns: repeat(6, minmax(0, 1fr))");
    expect(stylesCss).toMatch(/\[hidden\]\s*\{\s*display:\s*none\s*!important;/);
    expect(stylesCss).toContain("accent-color: var(--owo-accent-primary");
    expect(stylesCss).not.toContain("calc(100vh - 132px)");

    const viewerCss = readWebFile("src/viewer/viewer-shell.css");
    expect(viewerCss).toContain("@media (max-width: 1120px)");
    expect(viewerCss).toContain("@media (max-width: 1360px)");
    expect(viewerCss).toContain("minmax(320px, 1fr) minmax(200px, 240px)");
  });

  it("hardware-ui/styles.css enforces [data-owo-embedded='true'] 32px sub-nav contract with zero hardcoded hexes (#299)", () => {
    const hwCss = readWebFile("src/hardware-ui/styles.css");
    expect(hwCss).toMatch(/html\[data-owo-embedded="true"\]\s+\.owo-topbar\s*\{[^}]*display:\s*none/s);
    expect(hwCss).toContain("--owo-subnav-height, 32px");
    expect(hwCss).toContain("border-bottom: 1px solid var(--border-subtle, var(--owo-border-subtle))");
    expect(hwCss).toContain("padding: 0 12px");
    // Zero hardcoded hex literals in hardware-ui/styles.css — all colors inherit canonical theme tokens.
    expect(hwCss).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });
});
