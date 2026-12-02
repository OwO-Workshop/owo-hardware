export interface ThrottledInvoker {
  trigger(): void;
  cancel(): void;
}

function defaultMonotonicNowMs(): number {
  return typeof performance !== "undefined" ? performance.now() : Date.now();
}

/**
 * Leading + trailing edge throttler for high-frequency UI inputs (e.g. color pickers and sliders).
 * Delivers the first event immediately, limits steady-state rate to at most 1 call per `intervalMs`,
 * and guarantees the final resting value fires on the trailing edge so rapid drags never flood USB serial.
 */
export function createLeadingTrailingThrottle(
  callback: () => void,
  intervalMs: number,
  nowMs: () => number = defaultMonotonicNowMs,
): ThrottledInvoker {
  const safeIntervalMs = Number.isFinite(intervalMs) && intervalMs > 0 ? intervalMs : 0;
  let lastInvokeMs = -Infinity;
  let pendingTimer: ReturnType<typeof setTimeout> | null = null;
  let hasTrailingCall = false;

  const invokeNow = (): void => {
    lastInvokeMs = nowMs();
    hasTrailingCall = false;
    callback();
  };

  return {
    trigger(): void {
      const now = nowMs();
      const elapsed = now - lastInvokeMs;
      if (elapsed >= safeIntervalMs && pendingTimer === null) {
        invokeNow();
        return;
      }
      hasTrailingCall = true;
      if (pendingTimer === null) {
        const remainingMs = Math.max(0, Math.min(safeIntervalMs, safeIntervalMs - elapsed));
        pendingTimer = setTimeout(() => {
          pendingTimer = null;
          if (hasTrailingCall) {
            invokeNow();
          }
        }, remainingMs);
      }
    },
    cancel(): void {
      if (pendingTimer !== null) {
        clearTimeout(pendingTimer);
        pendingTimer = null;
      }
      hasTrailingCall = false;
    },
  };
}
