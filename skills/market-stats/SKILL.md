---
name: market-stats
description: Answer California real estate market-statistics questions using the isolated IDX Exchange MLS market-statistics client.
---

# California Market Statistics

Use this skill when asked about California housing-market statistics, sold prices, median prices, average prices, price per square foot, days on market, list-to-close ratios, active inventory, sold volume, or monthly market trends.

## Execution

Run the following command inside the isolated OpenClaw internship sandbox:

```bash
python3 /workspace/idx_market_client.py "What's the housing market like in Irvine?"
```

Replace the example question with the user's actual market question. Keep the question as a single shell argument. Never insert database credentials or execute SQL from the sandbox.

## Input requirements

Ask for a California city when none is provided. Supported optional filters include ZIP code, property subtype (condominium, townhouse, single-family residence), and reporting period in months. The default reporting period is 12 months.

## Response requirements

Use the returned JSON as the source of truth. Include the requested location and filters, reporting period, sold volume, median and average closing prices, average price per square foot, average days on market, average list-to-close ratio, and active inventory.

Report monthly median prices and month-over-month trends when available. Show the 12-month reporting timeline when requested. Include year-over-year trends only when the necessary historical months exist.

Clearly distinguish active listings from sold transactions and label all figures with the reporting period. Never treat missing months as months with zero sales. Never invent missing MLS values, historical trends, or unsupported comparisons.

If the client returns an error, explain the failure without guessing statistics.

## Security

The Docker client only exchanges request and response files with the Mac-side worker. MLS credentials and SQL access stay outside Docker. Do not access personal accounts, unrelated files, private services, or third-party model authorization.
