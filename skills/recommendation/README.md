# Week 7 - Property Recommendations

This week I worked on recommending similar properties based on a selected active listing.

## How it works

The similarity score combines:

- Price: up to 20 points
- Bedrooms: 15 points
- City: 15 points
- Square footage: up to 10 points
- Cosine similarity: up to 40 points

The five highest-scoring properties are returned along with their comparable price estimates.

For the price estimate, I use residential sales from the past six months in the same city and within 20% of the property's square footage. The average sold price per square foot is multiplied by the property's square footage.

## Running the skill

Start the worker from the project directory:

    .venv/bin/python -B skills/recommendation/recommendation_worker.py

Run the client inside the sandbox:

    python3 /workspace/idx_recommendation_client.py LISTING_ID

Use the internal listing ID from the property search.

## Testing

    .venv/bin/python -B skills/recommendation/test_recommendation.py

All eight regression tests passed. I also tested the comparable calculations using the actual MLS database.

## Pending

The full recommendation results still depend on completing the Week 6 embedding index. The ranking logic has been tested with synthetic data.

Live recommendations and model-driven OpenClaw testing are still pending.

The database connections are read-only, and the recommendation skill uses cached embeddings without making external API calls. The comparable prices are estimates, not appraisals.
