# SmartRestaurant

Local-first restaurant management frontend for ERPNext v15 and URY v2, without modifying upstream applications.

## First milestone

A setup wizard for a single restaurant, branch, operational warehouse, POS profile, selling price list, cost center and room. Configure company, country, currency, address, payment methods and administrator. Use ERPNext's supported setup workflow and API, then create URY records and validate relationships. Do not silently invent accounting defaults or tax rates. Require explicit confirmation before provisioning; never delete existing data. Re-running setup must detect and reuse existing records.

## Architecture

Docker-hosted FastAPI backend and web frontend; server-side ERPNext credentials, no credentials in browser storage. ERPNext is the source of truth for inventory, prices and accounting; URY for restaurant orders and kitchen workflows. SmartRestaurant provides simplified setup, menu editor and later digital signage integration. No internet required for normal local operations.

## Initial validation

Check installed apps and setup status; inspect DocType metadata; validate company, branch, restaurant, warehouse, payment accounts, write-off account and cost center, POS user and room assignment. Verify URY getBranch and getPosProfile for the actual cashier. Test order and payment before enabling production.

Status: planning; provisioning implementation and integration tests pending.

## Multi-branch support

Initial setup provisions one branch by default, not a permanent singleton. Additional branches can be provisioned independently under an existing company without rerunning the ERPNext setup wizard. Each branch has its own URY Restaurant, room(s), POS profile(s), operational warehouse(s), cashier assignments and display configuration. Use stable ERPNext document identifiers and explicit company/branch scope, not hardcoded names. Shared item catalog and recipes with optional branch-specific selling price lists, availability and promotions. Support stock transfers between warehouses and consolidated or branch-filtered reporting. Validate branch access server-side for every operation. Hide branch selector when only one authorized branch exists. Provisioning must be resumable, detect conflicts and never overwrite unrelated records. Existing company and accounting configuration must be preserved. Multi-branch provisioning and authorization are implementation requirements, not yet implemented.
