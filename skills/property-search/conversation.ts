import { parsePropertyQuery, type PropertyFilters } from "./parser.ts";
import { getSession, updateSession, clearSession } from "./session.ts";
import { getFollowUpQuestion } from "./followup.ts";

export interface ConversationResult {
  status: "followup" | "ready" | "reset";
  message: string;
  filters: PropertyFilters;
  conversationStep: number;
}

const unlimitedBudget =
  /\b(?:any\s+(?:price|budget)|no\s+(?:price\s+)?limit|without\s+(?:a\s+)?budget|regardless\s+of\s+price|budget\s+(?:doesn't|does not)\s+matter)\b/i;

const anyPropertyType =
  /\b(?:any\s+(?:property\s+)?type|all\s+(?:property\s+)?types|no\s+(?:property\s+)?type\s+preference|no preference)\b/i;

const resetCommand =
  /^(?:reset|start over|clear(?: search| filters| preferences)?|new search)$/i;

export async function handlePropertyMessage(
  userId: string,
  message: string
): Promise<ConversationResult> {
  const input = message.trim();

  if (!input) {
    throw new Error("A message is required.");
  }

  if (resetCommand.test(input)) {
    clearSession(userId);
    const session = getSession(userId);

    return {
      status: "reset",
      message: "Search preferences cleared. Which city would you like to search in?",
      filters: session.filters,
      conversationStep: session.conversationStep
    };
  }

  const previous = getSession(userId);
  const updates = await parsePropertyQuery(input);

  if (
    !updates.city &&
    !previous.filters.city &&
    /^(?:in\s+)?[a-z][a-z\s.-]{1,50}$/i.test(input) &&
    !/\b(?:home|house|property|condo|townhome|bed|bath|price|budget|pool|view|search|find|show|any|no)\b/i.test(input)
  ) {
    updates.city = input.replace(/^in\s+/i, "").trim();
  }

  if (
    updates.maxPrice === null &&
    previous.filters.city &&
    !previous.budgetSpecified &&
    /^\$?[\d,]+(?:\.\d+)?\s*(?:k|m|thousand|million)?$/i.test(input)
  ) {
    const parsed = await parsePropertyQuery("under " + input);
    updates.maxPrice = parsed.maxPrice;
  }

  const wantsUnlimited = unlimitedBudget.test(input);
  const wantsAnyType = anyPropertyType.test(input);

  const session = updateSession(
    userId,
    {
      ...updates,
      ...(wantsUnlimited ? { maxPrice: null } : {}),
      ...(wantsAnyType ? { type: null } : {})
    },
    {
      ...(wantsUnlimited ? { budgetSpecified: true } : {}),
      ...(wantsAnyType ? { typeSpecified: true } : {})
    }
  );

  const followup = getFollowUpQuestion(
    session.filters,
    session.budgetSpecified,
    session.typeSpecified
  );

  if (followup) {
    return {
      status: "followup",
      message: followup.question,
      filters: session.filters,
      conversationStep: session.conversationStep
    };
  }

  return {
    status: "ready",
    message: "Your search preferences are ready. Searching matching properties.",
    filters: session.filters,
    conversationStep: session.conversationStep
  };
}
