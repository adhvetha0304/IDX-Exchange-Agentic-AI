import test from "node:test";
import assert from "node:assert/strict";
import { getSession, updateSession, clearSession } from "./session.ts";

test("New sessions have empty preferences", () => {
  const user = "session-new-test";
  clearSession(user);
  const s = getSession(user);
  assert.equal(s.filters.city, null);
  assert.equal(s.filters.maxPrice, null);
  assert.equal(s.budgetSpecified, false);
  assert.equal(s.typeSpecified, false);
  assert.equal(s.conversationStep, 0);
  clearSession(user);
});

test("Updates preserve previously supplied filters", () => {
  const user = "session-merge-test";
  clearSession(user);
  updateSession(user, { city: "Irvine", beds: 3 });
  const s = updateSession(user, { maxPrice: 1200000 });
  assert.equal(s.filters.city, "Irvine");
  assert.equal(s.filters.beds, 3);
  assert.equal(s.filters.maxPrice, 1200000);
  assert.equal(s.budgetSpecified, true);
  assert.equal(s.conversationStep, 2);
  clearSession(user);
});

test("Explicit unlimited budget remains specified", () => {
  const user = "session-budget-test";
  clearSession(user);
  updateSession(user, { maxPrice: 900000 });
  const s = updateSession(user, { maxPrice: null }, { budgetSpecified: true });
  assert.equal(s.filters.maxPrice, null);
  assert.equal(s.budgetSpecified, true);
  clearSession(user);
});

test("Explicit any-type preference remains specified", () => {
  const user = "session-type-test";
  clearSession(user);
  updateSession(user, { type: "Condominium" });
  const s = updateSession(user, { type: null }, { typeSpecified: true });
  assert.equal(s.filters.type, null);
  assert.equal(s.typeSpecified, true);
  clearSession(user);
});

test("Sessions remain isolated and can be reset independently", () => {
  const alice = "session-isolation-a";
  const bob = "session-isolation-b";
  clearSession(alice);
  clearSession(bob);
  updateSession(alice, { city: "Irvine" });
  updateSession(bob, { city: "Anaheim" });
  clearSession(alice);
  assert.equal(getSession(alice).filters.city, null);
  assert.equal(getSession(bob).filters.city, "Anaheim");
  clearSession(alice);
  clearSession(bob);
});
