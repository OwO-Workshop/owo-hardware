export interface ThrottledInvoker {
  trigger(): void;
  flush(): void;
  cancel(): void;
}

/**
 * Leading + trailing edge throttler for high-frequency UI inputs (e.g. color pickers and sliders).
 * Delivers the first event immediately, limits steady-state rate to at most 1 call per `intervalMs`,
 * and guarantees the final resting value fires on the trailing edge so rapid drags never flood USB serial.
 */
export function createLeadingTrailingThrottle(
  callback: () => void,
  intervalMs: number,
  nowMs: () => number = () => Date.now(),
): ThrottledInvoker {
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
      if (elapsed >= intervalMs && pendingTimer === null) {
        invokeNow();
        return;
      }
      hasTrailingCall = true;
      if (pendingTimer === null) {
        const remainingMs = Math.max(0, intervalMs - elapsed);
        pendingTimer = setTimeout(() => {
          pendingTimer = null;
          if (hasTrailingCall) {
            invokeNow();
          }
        }, remainingMs);
      }
    },
    flush(): void {
      if (pendingTimer !== null) {
        clearTimeout(pendingTimer);
        pendingTimer = null;
      }
      if (hasTrailingCall) {
        invokeNow();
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
