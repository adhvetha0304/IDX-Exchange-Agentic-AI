import { validateMarketFilters } from "./filters.ts";

export function parseMarketQuestion(input: string) {
  if (typeof input !== "string" || input.length < 5 || input.length > 500) {
    throw new Error("Market question must contain 5 to 500 characters.");
  }

  const text = input.trim();

  const location = text.match(
    /\b(?:in|for|around)\s+([A-Za-z][A-Za-z .'-]*?)(?=\s+(?:zip|postal|for\s+(?:condos|townhomes|single|the|last|past|a\s+\d)|over|during|last|past|with|by\s+property|this\s+year)\b|[,?!]|$)/i
  );

  if (!location) {
    throw new Error("Please specify a California city, such as 'in Irvine'.");
  }

  const city = location[1]
    .replace(/[.,!?]+$/g, "")
    .trim()
    .replace(/\s+(?:california|ca)$/i, "")
    .trim();

  const zipMatch = text.match(/\b(?:zip|zipcode|postal\s+code)\s*:?\s*(\d{5})\b/i);

  const typeRules: Array<[RegExp, string]> = [
    [/\b(?:condos?|condominiums?)\b/i, "Condominium"],
    [/\b(?:townhomes?|townhouses?)\b/i, "Townhouse"],
    [/\b(?:single[\s-]?family(?:\s+(?:homes?|residences?))?|detached\s+homes?)\b/i, "SingleFamilyResidence"]
  ];

  const propertyType = typeRules.find(([pattern]) => pattern.test(text))?.[1];

  const periodMatch = text.match(/\b(?:last|past|over)\s+(\d{1,2})\s+months?\b/i);
  const months = periodMatch ? Number(periodMatch[1]) : 12;

  return validateMarketFilters({
    city,
    ...(zipMatch ? { zip: zipMatch[1] } : {}),
    ...(propertyType ? { propertyType } : {}),
    months
  });
}
