export interface MarketFilters {
  city: string;
  zip?: string;
  propertyType?: string;
  months?: number;
}

export function validateMarketFilters(input: unknown): Required<Pick<MarketFilters, "city" | "months">> & Pick<MarketFilters, "zip" | "propertyType"> {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("Market filters must be an object.");
  }

  const value = input as Record<string, unknown>;

  if (Object.keys(value).some(key => !["city", "zip", "propertyType", "months"].includes(key))) {
    throw new Error("Unknown market filter.");
  }

  if (typeof value.city !== "string" || !/^[A-Za-z][A-Za-z .'-]{0,79}$/.test(value.city.trim())) {
    throw new Error("A valid California city is required.");
  }

  if (value.zip !== undefined && (typeof value.zip !== "string" || !/^\d{5}$/.test(value.zip))) {
    throw new Error("ZIP must contain five digits.");
  }

  if (value.propertyType !== undefined &&
      (typeof value.propertyType !== "string" ||
       !/^[A-Za-z][A-Za-z0-9 ]{0,63}$/.test(value.propertyType))) {
    throw new Error("Invalid property type.");
  }

  const months = value.months === undefined ? 12 : value.months;

  if (!Number.isSafeInteger(months) || (months as number) < 1 || (months as number) > 24) {
    throw new Error("Reporting period must be between 1 and 24 months.");
  }

  return {
    city: value.city.trim(),
    ...(value.zip !== undefined ? { zip: value.zip as string } : {}),
    ...(value.propertyType !== undefined ? { propertyType: value.propertyType as string } : {}),
    months: months as number
  };
}
