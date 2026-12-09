import type {
  SchematicBoardId,
  SchematicSearchResult,
  SchematicThemeAppearance,
  SchematicViewer,
  SchematicViewportState,
} from "./schematic-viewer.js";

export interface SchematicControlsOptions {
  readonly container: HTMLElement;
  readonly viewer: SchematicViewer;
  readonly doc?: Document;
  readonly onError?: (error: unknown) => void;
}

const MAX_SEARCH_DROPDOWN_ITEMS = 12;

export class SchematicControls {
  private readonly container: HTMLElement;
  private readonly viewer: SchematicViewer;
  private readonly doc: Document;
  private readonly onError?: (error: unknown) => void;

  private readonly rootEl: HTMLElement;
  private readonly boardGroupEl: HTMLElement;
  private readonly sheetTabsEl: HTMLElement;
  private readonly searchInputEl: HTMLInputElement;
  private readonly searchResultsEl: HTMLElement;
  private readonly highlightsEl: HTMLElement;
  private readonly zoomLabelEl: HTMLElement;

  private currentResults: SchematicSearchResult[] = [];
  private readonly boundThemeListener: (event: Event) => void;

  constructor(options: SchematicControlsOptions) {
    this.container = options.container;
    this.viewer = options.viewer;
    this.doc = options.doc ?? options.container.ownerDocument ?? globalThis.document;
    this.onError = options.onError;

    this.rootEl = this.doc.createElement("div");
    this.rootEl.setAttribute("class", "owo-schematic-controls");

    this.boardGroupEl = this.doc.createElement("div");
    this.boardGroupEl.setAttribute("class", "owo-schematic-board-selector");
    this.boardGroupEl.setAttribute("role", "group");
    this.boardGroupEl.setAttribute("aria-label", "Schematic board selector");

    const boards: readonly { id: SchematicBoardId; label: string }[] = [
      { id: "terminal", label: "OwO Terminal V3" },
      { id: "pad", label: "OwO Pad 2×1" },
    ];
    for (const board of boards) {
      const btn = this.doc.createElement("button");
      btn.setAttribute("type", "button");
      btn.setAttribute("class", "owo-schematic-board-btn");
      btn.setAttribute("data-board", board.id);
      btn.textContent = board.label;
      btn.addEventListener("click", () => {
        void this.runAsync(async () => {
          const state = await this.viewer.setBoard(board.id);
          this.syncFromState(state);
        });
      });
      this.boardGroupEl.appendChild(btn);
    }

    this.sheetTabsEl = this.doc.createElement("div");
    this.sheetTabsEl.setAttribute("class", "owo-schematic-sheet-tabs");
    this.sheetTabsEl.setAttribute("role", "tablist");

    const searchWrapEl = this.doc.createElement("div");
    searchWrapEl.setAttribute("class", "owo-schematic-search");

    this.searchInputEl = this.doc.createElement("input") as HTMLInputElement;
    this.searchInputEl.setAttribute("type", "search");
    this.searchInputEl.setAttribute("class", "owo-schematic-search-input");
    this.searchInputEl.setAttribute("placeholder", "Search designator, value, or MPN…");
    this.searchInputEl.setAttribute("aria-label", "Search schematic components");
    this.searchInputEl.addEventListener("input", () => this.handleSearchInput());
    this.searchInputEl.addEventListener("keydown", (event: Event) => {
      const keyEvent = event as KeyboardEvent;
      if (keyEvent.key === "Enter" && this.currentResults.length > 0) {
        keyEvent.preventDefault();
        const first = this.currentResults[0];
        if (first) {
          void this.selectSearchResult(first);
        }
      }
    });

    this.searchResultsEl = this.doc.createElement("div");
    this.searchResultsEl.setAttribute("class", "owo-schematic-search-results");
    this.searchResultsEl.setAttribute("role", "listbox");

    searchWrapEl.appendChild(this.searchInputEl);
    searchWrapEl.appendChild(this.searchResultsEl);

    const actionsEl = this.doc.createElement("div");
    actionsEl.setAttribute("class", "owo-schematic-actions");

    this.zoomLabelEl = this.doc.createElement("span");
    this.zoomLabelEl.setAttribute("class", "owo-schematic-zoom-label mono");

    actionsEl.appendChild(
      this.makeActionButton("zoom-out", "−", "Zoom out", () => {
        const current = this.viewer.getViewportState();
        this.syncFromState(this.viewer.setZoom(current.zoom / 1.25));
      }),
    );
    actionsEl.appendChild(this.zoomLabelEl);
    actionsEl.appendChild(
      this.makeActionButton("zoom-in", "+", "Zoom in", () => {
        const current = this.viewer.getViewportState();
        this.syncFromState(this.viewer.setZoom(current.zoom * 1.25));
      }),
    );
    actionsEl.appendChild(
      this.makeActionButton("fit", "Fit", "Fit sheet to viewport", () => {
        this.syncFromState(this.viewer.fitToSheet());
      }),
    );
    actionsEl.appendChild(
      this.makeActionButton("reset", "Reset", "Reset zoom and pan", () => {
        this.syncFromState(this.viewer.resetView());
      }),
    );

    this.highlightsEl = this.doc.createElement("div");
    this.highlightsEl.setAttribute("class", "owo-schematic-highlights");

    this.rootEl.appendChild(this.boardGroupEl);
    this.rootEl.appendChild(this.sheetTabsEl);
    this.rootEl.appendChild(searchWrapEl);
    this.rootEl.appendChild(actionsEl);
    this.rootEl.appendChild(this.highlightsEl);
    this.container.replaceChildren(this.rootEl);

    this.boundThemeListener = (event: Event) => {
      const detail = (event as CustomEvent<{ appearance?: string }>).detail;
      if (detail?.appearance === "light" || detail?.appearance === "dark") {
        this.setThemeAppearance(detail.appearance);
      }
    };
    this.doc.documentElement?.addEventListener?.("owo:theme-change", this.boundThemeListener);

    this.syncFromState(this.viewer.getViewportState());
  }

  setThemeAppearance(appearance: SchematicThemeAppearance): void {
    this.rootEl.setAttribute("data-theme-appearance", appearance);
    this.viewer.setThemeAppearance(appearance);
  }

  syncFromState(state: SchematicViewportState): void {
    const boardButtons = this.boardGroupEl.querySelectorAll(".owo-schematic-board-btn");
    for (let i = 0; i < boardButtons.length; i += 1) {
      const btn = boardButtons[i];
      if (!btn) continue;
      const isSelected = btn.getAttribute("data-board") === state.board;
      btn.setAttribute("aria-pressed", isSelected ? "true" : "false");
    }

    const sheets = this.viewer.getSheets(state.board);
    const tabNodes: Node[] = [];
    for (const sheet of sheets) {
      const tab = this.doc.createElement("button");
      tab.setAttribute("type", "button");
      tab.setAttribute("role", "tab");
      tab.setAttribute("class", "owo-schematic-sheet-tab");
      tab.setAttribute("data-sheet-id", sheet.id);
      tab.setAttribute("aria-selected", sheet.id === state.sheet ? "true" : "false");
      tab.textContent = `${sheet.page}. ${sheet.title}`;
      tab.addEventListener("click", () => {
        void this.runAsync(async () => {
          const next = await this.viewer.setSheet(sheet.id);
          this.syncFromState(next);
        });
      });
      tabNodes.push(tab);
    }
    this.sheetTabsEl.replaceChildren(...tabNodes);

    this.zoomLabelEl.textContent = `${Math.round(state.zoom * 100)}%`;

    const pillNodes: Node[] = [];
    for (const des of state.highlight_designators) {
      const pill = this.doc.createElement("button");
      pill.setAttribute("type", "button");
      pill.setAttribute("class", "owo-schematic-highlight-pill mono");
      pill.setAttribute("data-designator", des);
      pill.textContent = des;
      pill.addEventListener("click", () => {
        void this.runAsync(async () => {
          const next = await this.viewer.focusDesignator(des, state.board);
          this.syncFromState(next);
        });
      });
      pillNodes.push(pill);
    }
    this.highlightsEl.replaceChildren(...pillNodes);
  }

  destroy(): void {
    this.doc.documentElement?.removeEventListener?.("owo:theme-change", this.boundThemeListener);
    this.container.replaceChildren();
  }

  private makeActionButton(
    actionId: string,
    label: string,
    ariaLabel: string,
    onClick: () => void,
  ): HTMLElement {
    const btn = this.doc.createElement("button");
    btn.setAttribute("type", "button");
    btn.setAttribute("class", "owo-schematic-action-btn");
    btn.setAttribute("data-action", actionId);
    btn.setAttribute("aria-label", ariaLabel);
    btn.textContent = label;
    btn.addEventListener("click", onClick);
    return btn;
  }

  private handleSearchInput(): void {
    const query = this.searchInputEl.value;
    this.currentResults = this.viewer.searchDesignators(query).slice(0, MAX_SEARCH_DROPDOWN_ITEMS);
    const items: Node[] = [];
    for (const result of this.currentResults) {
      const item = this.doc.createElement("button");
      item.setAttribute("type", "button");
      item.setAttribute("role", "option");
      item.setAttribute("class", "owo-schematic-search-item");
      item.setAttribute("data-designator", result.entry.designator);
      item.setAttribute("data-board", result.board);
      const summary = [result.entry.designator, result.entry.value, result.entry.mpn]
        .filter((part) => part.length > 0)
        .join(" · ");
      item.textContent = `${summary} (${result.board} p.${result.entry.page})`;
      item.addEventListener("click", () => {
        void this.selectSearchResult(result);
      });
      items.push(item);
    }
    this.searchResultsEl.replaceChildren(...items);
  }

  private async selectSearchResult(result: SchematicSearchResult): Promise<void> {
    await this.runAsync(async () => {
      const next = await this.viewer.focusDesignator(result.entry.designator, result.board);
      this.currentResults = [];
      this.searchResultsEl.replaceChildren();
      this.syncFromState(next);
    });
  }

  private async runAsync(task: () => Promise<void>): Promise<void> {
    try {
      await task();
    } catch (error) {
      if (this.onError) {
        this.onError(error);
      }
    }
  }
}
