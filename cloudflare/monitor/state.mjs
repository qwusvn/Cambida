export function nextState(previous, reachable, scheduledAt) {
  const sameOutcome = previous?.reachable === reachable;
  const contiguous = scheduledAt - previous?.scheduledAt === 60_000;
  const threshold = reachable ? 2 : 3;
  const consecutive = sameOutcome && contiguous ? Math.min(previous.consecutive + 1, threshold) : 1;
  // Start silent: do not emit a recovery until an outage has actually been notified.
  const notifiedReachable = previous?.notifiedReachable ?? true;
  const stableReachable = consecutive >= threshold ? reachable : (previous?.stableReachable ?? true);
  return { scheduledAt, reachable, consecutive, stableReachable, notifiedReachable };
}

export function needsNotification(state) {
  return state.stableReachable !== state.notifiedReachable && state.reachable === state.stableReachable;
}
