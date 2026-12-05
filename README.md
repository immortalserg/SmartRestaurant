# SmartRestaurant

Local-first restaurant management frontend for ERPNext v15 and URY v2, without modifying upstream applications.

## First milestone

A setup wizard for a single restaurant, branch, operational warehouse, POS profile, selling price list, cost center and room. Configure company, country, currency, address, payment methods and administrator. Use ERPNext's supported setup workflow and API, then create URY records and validate relationships. Do not silently invent accounting defaults or tax rates. Require explicit confirmation before provisioning; never delete existing data. Re-running setup must detect and reuse existing records.

## Architecture

Docker-hosted FastAPI backend and web frontend; server-side ERPNext credentials, no credentials in browser storage. ERPNext is the source of truth for inventory, prices and accounting; URY for restaurant orders and kitchen workflows. SmartRestaurant provides simplified setup, menu editor and later digital signage integration. No internet required for normal local operations.

## Initial validation

Check installed apps and setup status; inspect DocType metadata; validate company, branch, restaurant, warehouse, payment accounts, write-off account and cost center, POS user and room assignment. Verify URY getBranch and getPosProfile for the actual cashier. Test order and payment before enabling production.

Status: planning; provisioning implementation and integration tests pending.
