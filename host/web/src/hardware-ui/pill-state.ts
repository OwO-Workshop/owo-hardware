export type SemanticPillVariant =
  | "idle"
  | "thinking"
  | "working"
  | "happy"
  | "alert"
  | "sleeping";

const ALL_SEMANTIC_PILL_CLASSES: readonly string[] = [
  "owo-pill--idle",
  "owo-pill--thinking",
  "owo-pill--working",
  "owo-pill--happy",
  "owo-pill--alert",
  "owo-pill--sleeping",
];

export interface PillClassListLike {
  readonly classList: {
    add(...tokens: string[]): void;
    remove(...tokens: string[]): void;
  };
}

export function applySemanticPillState(
  el: PillClassListLike,
  variant: SemanticPillVariant | null,
): void {
  el.classList.remove(...ALL_SEMANTIC_PILL_CLASSES);
  if (variant) {
    el.classList.add(`owo-pill--${variant}`);
  }
}
