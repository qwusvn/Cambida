import assert from "node:assert/strict";
import { test } from "node:test";
import { needsNotification, nextState } from "./state.mjs";

test("notifies once after three failures and after two confirmed recoveries", () => {
  let state;
  const step = (ok, minute) => (state = nextState(state, ok, minute * 60_000));
  for (const [minute, ok] of [[1, true], [2, false], [3, false]]) {
    assert.equal(needsNotification(step(ok, minute)), false);
  }
  assert.equal(needsNotification(step(false, 4)), true);
  state.notifiedReachable = false;
  assert.equal(needsNotification(step(false, 5)), false);
  assert.equal(needsNotification(step(true, 6)), false);
  assert.equal(needsNotification(step(true, 7)), true);
  state.notifiedReachable = true;
  assert.equal(needsNotification(step(true, 8)), false);
});

test("a missed cron resets the failure streak; delivery failure is not treated as success", () => {
  let state = nextState(undefined, false, 60_000);
  state = nextState(state, false, 180_000);
  state = nextState(state, false, 240_000);
  assert.equal(needsNotification(state), false);
  state = nextState(state, false, 300_000);
  assert.equal(needsNotification(state), true);
  state = nextState(state, false, 360_000);
  assert.equal(needsNotification(state), true);
  state = nextState(state, true, 420_000);
  assert.equal(needsNotification(state), false);
  state = nextState(state, true, 480_000);
  assert.equal(needsNotification(state), false);
});
