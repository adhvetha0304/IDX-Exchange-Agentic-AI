import assert from "node:assert/strict";
import { buildMarketTrends } from "./trends.ts";

function monthly(month: string, price: number, sales = 10) {
  return {
    month,
    sales,
    validPrices: sales,
    averagePrice: price,
    medianPrice: price,
    averagePricePerSqft: 500,
    averageDaysOnMarket: 30,
    averageListToCloseRatio: 98
  };
}

const input = {
  filters: { months: 12 },
  period: { start: "2025-12-01", end: "2026-11-28" },
  monthly: [
    monthly("2025-03", 400000),
    monthly("2026-03", 500000),
    monthly("2026-04", 550000),
    monthly("2026-06", 600000)
  ]
} as Parameters<typeof buildMarketTrends>[0];

const result = buildMarketTrends(input);

assert.equal(result.timeline.length, 12);
console.log("PASS: twelve-month reporting timeline");

assert.equal(result.availableMonths, 3);
assert.equal(result.missingMonths.length, 9);
console.log("PASS: historical coverage");

const march = result.timeline.find(row => row.month === "2026-03")!;
const april = result.timeline.find(row => row.month === "2026-04")!;
const may = result.timeline.find(row => row.month === "2026-05")!;
const june = result.timeline.find(row => row.month === "2026-06")!;

assert.equal(april.monthOverMonth.medianPricePercent, 10);
console.log("PASS: month-over-month calculation");

assert.equal(march.yearOverYear.medianPricePercent, 25);
console.log("PASS: year-over-year calculation");

assert.equal(may.dataAvailable, false);
assert.equal(may.metrics, null);
console.log("PASS: missing months are not treated as zero");

assert.equal(june.monthOverMonth.medianPricePercent, null);
console.log("PASS: missing comparison periods");

const empty = buildMarketTrends({ ...input, monthly: [] });

assert.equal(empty.availableMonths, 0);
assert.equal(empty.missingMonths.length, 12);
assert.equal(empty.yearOverYearAvailable, false);
console.log("PASS: empty historical dataset");

console.log("ALL SEVEN MARKET TREND TESTS PASSED");
