import test from "node:test";
import assert from "node:assert/strict";
import { parsePropertyQuery } from "./parser.ts";
import { getFollowUpQuestion } from "./followup.ts";

test("Missing city triggers a city question", async () => {
  const f = await parsePropertyQuery("Find homes");
  assert.equal(getFollowUpQuestion(f)?.field, "city");
});

test("Missing budget triggers a budget question", async () => {
  const f = await parsePropertyQuery("Find homes in Irvine");
  assert.equal(getFollowUpQuestion(f)?.field, "maxPrice");
});

test("Missing property type triggers a type question", async () => {
  const f = await parsePropertyQuery("Find homes in Irvine under $1.2M");
  assert.equal(getFollowUpQuestion(f)?.field, "type");
});

test("Unlimited budget and any type need no further questions", async () => {
  const f = await parsePropertyQuery("Find homes in Irvine");
  assert.equal(getFollowUpQuestion(f, true, true), null);
});

test("Complete property search needs no follow-up", async () => {
  const f = await parsePropertyQuery("Find condos in Irvine under $1.2M");
  assert.equal(getFollowUpQuestion(f), null);
});
