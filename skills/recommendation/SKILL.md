---
name: recommendation
description: Recommend similar active California MLS properties using structured similarity, cached semantic embeddings and sold comparable pricing.
---

# Property Recommendations

Use this skill when a user requests properties similar to a specific active listing.

Run inside the isolated internship sandbox:

    python3 /workspace/idx_recommendation_client.py LISTING_ID

Replace LISTING_ID with the positive internal listing ID obtained from an actual property search result.

Do not guess listing identifiers or substitute an MLS display number.

Return up to five recommendations ranked by total similarity score.

Structured similarity contributes up to 60 points. Semantic similarity contributes up to 40 points.

For each recommendation, include available property details, similarity score, comparable price estimate, comparable count and percentage difference from the listing price.

Comparable estimates use recent residential sales from california_sold in the same city and within 20 percent of the property's living area.

Treat comparable estimates as estimates, not formal appraisals.

Response statuses:

- ready: present the returned recommendations.
- not_found: ask the user to select an existing active listing.
- index_incomplete: explain that semantic indexing is incomplete.
- error: report that the request could not be processed.

Never invent listings, scores, embeddings or comparable prices.

The local recommendation worker must be running.

Do not execute arbitrary SQL, modify MLS records, access personal accounts or call external embedding APIs through this skill.
