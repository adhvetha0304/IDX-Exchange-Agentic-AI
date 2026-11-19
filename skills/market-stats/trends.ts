import type { getMarketStatistics } from "./stats.ts";

type MarketResult = Awaited<ReturnType<typeof getMarketStatistics>>;
type MonthlyMetric = MarketResult["monthly"][number];

function monthShift(month: string, offset: number): string {
  const [year, number] = month.split("-").map(Number);
  const date = new Date(Date.UTC(year, number - 1 + offset, 1));
  return date.toISOString().slice(0, 7);
}

function change(current: number | null, previous: number | null): number | null {
  if (current === null || previous === null || previous === 0) return null;
  return 100 * (current - previous) / previous;
}

function comparable(current: MonthlyMetric | undefined, previous: MonthlyMetric | undefined) {
  return {
    salesPercent: current && previous ? change(current.sales, previous.sales) : null,
    averagePricePercent: change(current?.averagePrice ?? null, previous?.averagePrice ?? null),
    medianPricePercent: change(current?.medianPrice ?? null, previous?.medianPrice ?? null),
    pricePerSqftPercent: change(current?.averagePricePerSqft ?? null, previous?.averagePricePerSqft ?? null),
    daysOnMarketPercent: change(current?.averageDaysOnMarket ?? null, previous?.averageDaysOnMarket ?? null),
    listToCloseRatioPercent: change(current?.averageListToCloseRatio ?? null, previous?.averageListToCloseRatio ?? null)
  };
}

export function buildMarketTrends(result: MarketResult) {
  const monthMap = new Map(result.monthly.map(row => [row.month, row]));
  const endMonth = result.period.end.slice(0, 7);

  const months = Array.from({ length: result.filters.months }, (_, index) =>
    monthShift(endMonth, index - result.filters.months + 1)
  );

  const timeline = months.map(month => {
    const current = monthMap.get(month);
    const previousMonth = monthMap.get(monthShift(month, -1));
    const previousYear = monthMap.get(monthShift(month, -12));

    return {
      month,
      dataAvailable: current !== undefined,
      metrics: current ?? null,
      monthOverMonth: comparable(current, previousMonth),
      yearOverYear: comparable(current, previousYear)
    };
  });

  return {
    period: result.period,
    timeline,
    availableMonths: timeline.filter(row => row.dataAvailable).length,
    missingMonths: timeline.filter(row => !row.dataAvailable).map(row => row.month),
    yearOverYearAvailable: timeline.some(row =>
      Object.values(row.yearOverYear).some(value => value !== null)
    ),
    note: "Missing months and unavailable comparisons are reported as null, not zero."
  };
}
