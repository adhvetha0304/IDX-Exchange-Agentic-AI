import assert from "node:assert/strict";
import { createHandler } from "./bridge.mjs";

let calls = 0;

const handler = createHandler(async message => {
    calls++;
    return "Synthetic response: " + message;
}, "demo-owner");

const ctx = {
    channelId: "whatsapp",
    accountId: "default",
    senderId: "demo-owner",
    conversationId: "demo-owner"
};

const event = {
    isGroup: false,
    content: "Find a home"
};

const result = await handler(event, ctx);
assert.equal(result.text, "Synthetic response: Find a home");

await handler(event, { ...ctx, senderId: "unknown" });
await handler(event, { ...ctx, conversationId: "unknown" });
await handler(event, { ...ctx, accountId: "unknown" });
await handler({ ...event, isGroup: true }, ctx);
await handler({ ...event, content: "x".repeat(501) }, ctx);
await handler(event, { ...ctx, channelId: "other" });

assert.equal(calls, 1);

const failing = createHandler(async () => {
    throw new Error("Test failure");
}, "demo-owner");

assert.equal(
    (await failing(event, ctx)).text,
    "The real estate assistant is temporarily unavailable."
);

console.log("PASS: authorized request routing");
console.log("PASS: unauthorized sender and conversation blocked");
console.log("PASS: group and invalid input blocked");
console.log("PASS: error handling");
