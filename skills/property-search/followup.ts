import type { PropertyFilters } from "./parser.ts";

export type FollowUpQuestion = {
  field: "city" | "maxPrice" | "type";
  question: string;
} | null;

export function getFollowUpQuestion(
  filters: PropertyFilters,
  budgetSpecified = filters.maxPrice !== null,
  typeSpecified = filters.type !== null
): FollowUpQuestion {
  if (!filters.city?.trim()) {
    return {
      field: "city",
      question: "Which city would you like to search in?"
    };
  }

  if (!budgetSpecified) {
    return {
      field: "maxPrice",
      question: "Do you have a maximum budget, or would you like to see homes at any price?"
    };
  }

  if (!typeSpecified) {
    return {
      field: "type",
      question: "Do you prefer a condo, townhome, single-family home, or any property type?"
    };
  }

  return null;
}
