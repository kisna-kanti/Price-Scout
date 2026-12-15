# Project Definition

## Goal
Build an agent that finds the price of one product on two or three websites. The agent returns a ranked table.

## Input
A product name. Example: "1TB NVMe SSD".

## Output
A table with these columns:

| Column | Description |
|---|---|
| site | Name of the website |
| title | Product title on the page |
| price | Price shown on the page |
| url | Link to the product page |

The cheapest item is first.

## Scope

**In scope:**
- Read-only work. The agent only reads pages.
- Two or three shopping sites that allow automated access.
- Search, scroll, and read product listings.

**Out of scope:**
- Login, payment, and checkout.
- Sites that block bots or use CAPTCHAs.
- Form submission.

## Success criteria
The project is complete when:
1. The agent finishes a run on two sites without help.
2. The output table has correct prices. Check at least three prices by hand.
3. The agent stops safely when it is stuck. The log shows the reason.

## Learning goals
- Understand the agent loop (observe, decide, act).
- Understand why web pages are hard for agents.
- Add guardrails, logs, and loop detection.
