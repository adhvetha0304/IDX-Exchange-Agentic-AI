import type { RowDataPacket } from "mysql2/promise";
import { query } from "../property-search/db.ts";
import { validateMarketFilters } from "./filters.ts";
import type { MarketFilters } from "./filters.ts";

interface AggregateRow extends RowDataPacket {
  sales: number;
  averagePrice: number | null;
  averagePricePerSqft: number | null;
  averageDaysOnMarket: number | null;
  averageListToCloseRatio: number | null;
  validPrices: number;
}

interface MedianRow extends RowDataPacket {
  medianPrice: number | null;
}

interface MonthlyRow extends AggregateRow {
  month: string;
}

interface MonthlyMedianRow extends RowDataPacket {
  month: string;
  medianPrice: number | null;
}

interface InventoryRow extends RowDataPacket {
  activeInventory: number;
}

function dateBounds(months: number) {
  const now = new Date();
  const end = now.toISOString().slice(0, 10);
  const startDate = new Date(Date.UTC(
    now.getUTCFullYear(),
    now.getUTCMonth() - months + 1,
    1
  ));
  const start = startDate.toISOString().slice(0, 10);
  return { start, end };
}

function numberOrNull(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

export async function getMarketStatistics(input: MarketFilters) {
  const filters = validateMarketFilters(input);
  const { start, end } = dateBounds(filters.months);

  const conditions = [
    "City = ?",
    "CloseDate >= ?",
    "CloseDate <= ?",
    "CloseDate REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'"
  ];

  const params: (string | number)[] = [filters.city, start, end];

  if (filters.zip) {
    conditions.push("PostalCode = ?");
    params.push(filters.zip);
  }

  if (filters.propertyType) {
    conditions.push("PropertySubType = ?");
    params.push(filters.propertyType);
  }

  const where = conditions.join(" AND ");
  const comparisonDate = new Date(`${start}T00:00:00Z`);
  comparisonDate.setUTCFullYear(comparisonDate.getUTCFullYear() - 1);
  const monthlyParams = [...params];
  monthlyParams[1] = comparisonDate.toISOString().slice(0, 10);

  const metrics = `
    COUNT(*) AS sales,
    COUNT(CASE WHEN ClosePrice > 0 THEN 1 END) AS validPrices,
    AVG(CASE WHEN ClosePrice > 0 THEN ClosePrice END) AS averagePrice,
    AVG(CASE WHEN ClosePrice > 0 AND LivingArea > 0
      THEN ClosePrice / LivingArea END) AS averagePricePerSqft,
    AVG(CASE WHEN DaysOnMarket >= 0 THEN DaysOnMarket END) AS averageDaysOnMarket,
    AVG(CASE WHEN ClosePrice > 0 AND ListPrice > 0
      THEN 100 * ClosePrice / ListPrice END) AS averageListToCloseRatio
  `;

  const summarySql = `
    SELECT ${metrics}
    FROM california_sold
    WHERE ${where}
  `;

  const medianSql = `
    SELECT AVG(ClosePrice) AS medianPrice
    FROM (
      SELECT ClosePrice,
        ROW_NUMBER() OVER (ORDER BY ClosePrice) AS position,
        COUNT(*) OVER () AS total
      FROM california_sold
      WHERE ${where} AND ClosePrice > 0
    ) ranked
    WHERE position IN (
      FLOOR((total + 1) / 2),
      FLOOR((total + 2) / 2)
    )
  `;

  const monthlySql = `
    SELECT LEFT(CloseDate, 7) AS month, ${metrics}
    FROM california_sold
    WHERE ${where}
    GROUP BY LEFT(CloseDate, 7)
    ORDER BY month
  `;

  const monthlyMedianSql = `
    SELECT month, AVG(ClosePrice) AS medianPrice
    FROM (
      SELECT LEFT(CloseDate, 7) AS month,
        ClosePrice,
        ROW_NUMBER() OVER (
          PARTITION BY LEFT(CloseDate, 7)
          ORDER BY ClosePrice
        ) AS position,
        COUNT(*) OVER (
          PARTITION BY LEFT(CloseDate, 7)
        ) AS total
      FROM california_sold
      WHERE ${where} AND ClosePrice > 0
    ) ranked
    WHERE position IN (
      FLOOR((total + 1) / 2),
      FLOOR((total + 2) / 2)
    )
    GROUP BY month
  `;

  const inventoryConditions = ["L_City = ?", "L_Status = ?"];
  const inventoryParams: (string | number)[] = [filters.city, "Active"];

  if (filters.zip) {
    inventoryConditions.push("L_Zip = ?");
    inventoryParams.push(filters.zip);
  }

  if (filters.propertyType) {
    inventoryConditions.push("L_Type_ = ?");
    inventoryParams.push(filters.propertyType);
  }

  const inventorySql = `
    SELECT COUNT(*) AS activeInventory
    FROM rets_property
    WHERE ${inventoryConditions.join(" AND ")}
  `;

  const [summaryRows, medianRows, monthlyRows, monthlyMedianRows, inventoryRows] = await Promise.all([
    query<AggregateRow>(summarySql, params),
    query<MedianRow>(medianSql, params),
    query<MonthlyRow>(monthlySql, monthlyParams),
    query<MonthlyMedianRow>(monthlyMedianSql, monthlyParams),
    query<InventoryRow>(inventorySql, inventoryParams)
  ]);

  const summary = summaryRows[0];
  const median = medianRows[0];
  const inventory = inventoryRows[0];
  const monthlyMedianMap = new Map(
    monthlyMedianRows.map(row => [row.month, numberOrNull(row.medianPrice)])
  );

  const formatMetrics = (row: AggregateRow) => ({
    sales: Number(row.sales),
    validPrices: Number(row.validPrices),
    averagePrice: numberOrNull(row.averagePrice),
    averagePricePerSqft: numberOrNull(row.averagePricePerSqft),
    averageDaysOnMarket: numberOrNull(row.averageDaysOnMarket),
    averageListToCloseRatio: numberOrNull(row.averageListToCloseRatio)
  });

  return {
    filters,
    period: { start, end },
    summary: {
      ...formatMetrics(summary),
      medianPrice: numberOrNull(median?.medianPrice),
      activeInventory: Number(inventory.activeInventory)
    },
    monthly: monthlyRows.map(row => ({
      month: row.month,
      ...formatMetrics(row),
      medianPrice: monthlyMedianMap.get(row.month) ?? null
    })),
    dataQuality: {
      historicalMonthsAvailable: monthlyRows.filter(row => row.month >= start.slice(0, 7)).length,
      requestedMonths: filters.months,
      completeHistory: monthlyRows.filter(row => row.month >= start.slice(0, 7)).length === filters.months,
      note: monthlyRows.filter(row => row.month >= start.slice(0, 7)).length < filters.months
        ? "Historical data does not cover every requested month."
        : null
    }
  };
}
