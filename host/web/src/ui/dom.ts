/** Auto-dismiss lifetime for transient status/error toasts (ms). */
const TOAST_DURATION_MS = 3200;

export function requireElement<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) {
    throw new Error(`Missing required DOM element #${id}`);
  }
  return el as T;
}

export function setInputValueIfUnfocused(input: HTMLInputElement, nextValue: string): void {
  if (document.activeElement === input) {
    return;
  }
  const unchanged =
    input.type === "color"
      ? input.value.toLowerCase() === nextValue.toLowerCase()
      : input.value === nextValue;
  if (!unchanged) {
    input.value = nextValue;
  }
}

export function showToast(message: string, isError: boolean = false): void {
  const region = requireElement<HTMLDivElement>("toast-region");
  const item = document.createElement("div");
  item.className = isError ? "toast toast--error" : "toast";
  item.textContent = message;
  region.appendChild(item);
  setTimeout(() => {
    item.remove();
  }, TOAST_DURATION_MS);
}

export function reportIfFailed(result: {
  readonly ok: boolean;
  readonly error?: { readonly message: string };
}): void {
  if (!result.ok && result.error) {
    showToast(result.error.message, true);
  }
}

export function initializeTabs(): void {
  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>(".tab-btn"));
  const panels = Array.from(document.querySelectorAll<HTMLElement>(".panel"));

  const activateTab = (targetTab: string): void => {
    const valid = tabButtons.some((btn) => btn.dataset.tab === targetTab);
    if (!valid) {
      return;
    }
    for (const btn of tabButtons) {
      const active = btn.dataset.tab === targetTab;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    }
    for (const panel of panels) {
      panel.hidden = panel.id !== `panel-${targetTab}`;
    }
  };

  for (const button of tabButtons) {
    button.addEventListener("click", () => {
      const targetTab = button.dataset.tab;
      if (targetTab) {
        activateTab(targetTab);
      }
    });
  }

  const syncFromHash = (): void => {
    const hashTab = window.location.hash.replace(/^#/, "").trim().toLowerCase();
    if (hashTab.length > 0) {
      activateTab(hashTab);
    }
  };

  syncFromHash();
  window.addEventListener("hashchange", syncFromHash);
}
