import type { PropertyFilters } from "./parser.ts";

const keys = [
  "city", "maxPrice", "beds", "baths", "sqft",
  "type", "pool", "hasView", "maxHOA"
] as const;

const types = new Set([
  "Condominium",
  "Townhouse",
  "SingleFamilyResidence",
  "UnimprovedLand"
]);

function validNumber(
  value: unknown,
  max: number,
  integer = false
): boolean {
  return typeof value === "number" &&
    Number.isFinite(value) &&
    value >= 0 &&
    value <= max &&
    (!integer || Number.isSafeInteger(value));
}

export function validatePropertyFilters(
  input: unknown
): PropertyFilters {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("Invalid property filters.");
  }

  const source = input as Record<string, unknown>;

  if (
    Object.keys(source).length !== keys.length ||
    Object.keys(source).some(key => !keys.includes(key as typeof keys[number])) ||
    keys.some(key => !(key in source))
  ) {
    throw new Error("Unexpected property filter fields.");
  }

  const city = source.city;

  if (
    typeof city !== "string" ||
    city.length < 2 ||
    city.length > 60 ||
    !/^[A-Za-z][A-Za-z .'-]*$/.test(city) ||
    city.trim() !== city
  ) {
    throw new Error("Invalid property search city.");
  }

  const numeric: Array<[string, number, boolean]> = [
    ["maxPrice", 1000000000, false],
    ["beds", 50, true],
    ["baths", 50, false],
    ["sqft", 1000000, true],
    ["maxHOA", 1000000, false]
  ];

  for (const [key, max, integer] of numeric) {
    const value = source[key];
    if (value !== null && !validNumber(value, max, integer)) {
      throw new Error("Invalid numeric property filter: " + key);
    }
  }

  if (source.type !== null && !types.has(source.type as string)) {
    throw new Error("Invalid property type.");
  }

  for (const key of ["pool", "hasView"]) {
    if (source[key] !== null && source[key] !== "True" && source[key] !== "False") {
      throw new Error("Invalid property flag: " + key);
    }
  }

  return Object.fromEntries(
    keys.map(key => [key, source[key]])
  ) as unknown as PropertyFilters;
}
