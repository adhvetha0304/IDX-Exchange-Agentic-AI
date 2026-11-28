import assert from "node:assert/strict";
import { validatePropertyFilters } from "./validate_filters.ts";
import { formatListingCard, formatSoldCard } from "./format.ts";
import type { ListingRow } from "./search.ts";
import type { SoldRow } from "./comps.ts";

const filters = {
  city: "Irvine",
  maxPrice: 1500000,
  beds: 3,
  baths: 2,
  sqft: 1500,
  type: "SingleFamilyResidence",
  pool: "True",
  hasView: null,
  maxHOA: 500
};

assert.deepEqual(validatePropertyFilters(filters), filters);
console.log("PASS: valid property filters");

assert.throws(() => validatePropertyFilters({...filters, maxPrice: -1}));
console.log("PASS: negative price rejected");

assert.throws(() => validatePropertyFilters({...filters, beds: 2.5}));
console.log("PASS: invalid bedroom count rejected");

assert.throws(() => validatePropertyFilters({...filters, city: ""}));
console.log("PASS: missing city rejected");

assert.throws(() => validatePropertyFilters({...filters, type: "Invalid"}));
console.log("PASS: invalid property type rejected");

assert.throws(() => validatePropertyFilters({...filters, pool: "Invalid"}));
console.log("PASS: invalid property flag rejected");

assert.throws(() => validatePropertyFilters({...filters, extra: true}));
console.log("PASS: unexpected fields rejected");

const listing = {
  L_Address: "123 Test Street",
  L_City: "Irvine",
  price: 1250000,
  beds: 3,
  baths: 2.5,
  sqft: 1800,
  type: "SingleFamilyResidence",
  DaysOnMarket: 20,
  PhotoCount: 15,
  L_ListingID: "TEST001"
} as ListingRow;

const card = formatListingCard(listing);

for (const value of [
  "123 Test Street",
  "Irvine",
  "$1,250,000",
  "Bedrooms: 3 | Bathrooms: 2.5",
  "1800 sqft",
  "Photos available: 15",
  "Listing ID: TEST001"
]) {
  assert.ok(card.includes(value));
}

console.log("PASS: complete property card formatting");

const missing = formatListingCard({
  ...listing,
  price: null,
  beds: null,
  PhotoCount: null
} as ListingRow);

assert.ok(missing.includes("Price: Not available"));
assert.ok(missing.includes("Bedrooms: N/A"));
assert.ok(missing.includes("Photos available: N/A"));
console.log("PASS: missing listing values handled");

const sold = formatSoldCard({
  UnparsedAddress: "456 Test Street",
  City: "Irvine",
  ClosePrice: 1100000,
  CloseDate: "2026-08-15",
  BedroomsTotal: 3,
  BathroomsTotalInteger: 2,
  LivingArea: 1600,
  DaysOnMarket: 30
} as SoldRow);

assert.ok(sold.includes("$1,100,000"));
assert.ok(sold.includes("2026-08-15"));
assert.ok(sold.includes("1600 sqft"));
console.log("PASS: sold comparable formatting");

console.log("ALL TEN PROPERTY REGRESSION TESTS PASSED");
