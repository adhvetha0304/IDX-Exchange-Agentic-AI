import type { PropertyFilters } from "./parser.ts";

export interface UserSession {
  filters: PropertyFilters;
  conversationStep: number;
  budgetSpecified: boolean;
  typeSpecified: boolean;
}

const sessions = new Map<string, UserSession>();

function emptyFilters(): PropertyFilters {
  return {
    city: null,
    maxPrice: null,
    beds: null,
    baths: null,
    sqft: null,
    type: null,
    pool: null,
    hasView: null,
    maxHOA: null
  };
}

export function getSession(userId: string): UserSession {
  if (!userId.trim()) {
    throw new Error("A session identifier is required.");
  }

  let session = sessions.get(userId);

  if (!session) {
    session = {
      filters: emptyFilters(),
      conversationStep: 0,
      budgetSpecified: false,
      typeSpecified: false
    };
    sessions.set(userId, session);
  }

  return {
    filters: { ...session.filters },
    conversationStep: session.conversationStep,
    budgetSpecified: session.budgetSpecified,
    typeSpecified: session.typeSpecified
  };
}

export function updateSession(
  userId: string,
  updates: Partial<PropertyFilters>,
  options: { budgetSpecified?: boolean; typeSpecified?: boolean } = {}
): UserSession {
  const current = getSession(userId);

  const next: UserSession = {
    filters: { ...current.filters },
    conversationStep: current.conversationStep + 1,
    budgetSpecified:
      options.budgetSpecified ??
      (current.budgetSpecified || updates.maxPrice != null),
    typeSpecified:
      options.typeSpecified ??
      (current.typeSpecified || updates.type != null)
  };

  for (const key of Object.keys(next.filters) as (keyof PropertyFilters)[]) {
    const value = updates[key];
    if (value !== undefined && value !== null) {
      (next.filters as unknown as Record<string, unknown>)[key] = value;
    } else if (
      key === "maxPrice" &&
      value === null &&
      options.budgetSpecified === true
    ) {
      next.filters.maxPrice = null;
    } else if (
      key === "type" &&
      value === null &&
      options.typeSpecified === true
    ) {
      next.filters.type = null;
    }
  }

  sessions.set(userId, next);

  return getSession(userId);
}

export function clearSession(userId: string): void {
  sessions.delete(userId);
}
