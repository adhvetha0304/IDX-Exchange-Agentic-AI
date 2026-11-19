import { handlePropertyMessage } from "./conversation.ts";
import { validatePropertyFilters } from "./validate_filters.ts";
import { searchActiveListings } from "./search.ts";
import { getSoldComps } from "./comps.ts";
import { formatListingCard, formatSoldCard } from "./format.ts";

export async function handleConversationSearch(
  userId: string,
  message: string,
  includeComps = false
) {
  const conversation = await handlePropertyMessage(userId, message);

  if (conversation.status !== "ready") {
    return {
      ...conversation,
      listingCount: 0,
      listingCards: [],
      soldCards: []
    };
  }

  const filters = validatePropertyFilters(conversation.filters);
  const listings = await searchActiveListings(filters, 1, 10);
  const sold = includeComps ? await getSoldComps(filters.city!, 12) : [];

  return {
    ...conversation,
    message: listings.length
      ? "Found matching properties."
      : "No active properties matched your search preferences.",
    listingCount: listings.length,
    listingCards: listings.map(formatListingCard),
    soldCards: sold.slice(0, 5).map(formatSoldCard)
  };
}
