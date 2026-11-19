import { parseMarketQuestion } from "./parser.ts";
import { getMarketStatistics } from "./stats.ts";
import { buildMarketTrends } from "./trends.ts";

const money = (value: number | null) =>
  value === null ? "unavailable" : "$" + Math.round(value).toLocaleString("en-US");

const decimal = (value: number | null, suffix = "") =>
  value === null ? "unavailable" : value.toFixed(1) + suffix;

export async function answerMarketQuestion(question: string) {
  const filters = parseMarketQuestion(question);
  const statistics = await getMarketStatistics(filters);
  const trends = buildMarketTrends(statistics);
  const { summary } = statistics;

  const location = [
    filters.city,
    filters.zip ? `ZIP ${filters.zip}` : null,
    filters.propertyType ?? null
  ].filter(Boolean).join(", ");

  const latest = [...trends.timeline].reverse().find(row => row.dataAvailable);

  const lines = [
    `Market statistics for ${location}`,
    `Reporting period: ${statistics.period.start} through ${statistics.period.end}`,
    `Sold properties: ${summary.sales}`,
    `Median closing price: ${money(summary.medianPrice)}`,
    `Average closing price: ${money(summary.averagePrice)}`,
    `Average sale price per square foot: ${money(summary.averagePricePerSqft)}`,
    `Average days on market: ${decimal(summary.averageDaysOnMarket, " days")}`,
    `Average list-to-close price ratio: ${decimal(summary.averageListToCloseRatio, "%")}`,
    `Current active inventory: ${summary.activeInventory}`,
    `Historical months available: ${trends.availableMonths} of ${filters.months}`,
    `Latest available sales month: ${latest?.month ?? "unavailable"}`,
    `Latest median-price MoM change: ${latest ? decimal(latest.monthOverMonth.medianPricePercent, "%") : "unavailable"}`,
    `Latest median-price YoY change: ${latest ? decimal(latest.yearOverYear.medianPricePercent, "%") : "unavailable"}`,
    trends.missingMonths.length
      ? `Missing months: ${trends.missingMonths.join(", ")}`
      : "All requested months have sales observations.",
    !trends.yearOverYearAvailable
      ? "Year-over-year comparison unavailable because corresponding prior-year data is missing."
      : "Year-over-year comparisons are available where both months have observations."
  ];

  return {
    status: "ready",
    question,
    filters,
    message: lines.join("\n"),
    summary,
    trends
  };
}
