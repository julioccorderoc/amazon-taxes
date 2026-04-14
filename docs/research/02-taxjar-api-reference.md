# TaxJar API Reference

> Complete endpoint reference for TaxJar's REST API. Understanding this API surface is critical for knowing what functionality we need to replicate.

## Connection Details

- **Base URL:** `https://api.taxjar.com/v2/`
- **Sandbox URL:** `https://api.sandbox.taxjar.com/v2/`
- **Auth:** `Authorization: Bearer <API_KEY>` or `Token token="<API_KEY>"`
- **Official SDKs:** Python, Node.js, Ruby, PHP, C#/.NET, Java, Go
- **Python package:** `pip install taxjar` (supports Python 2.7+/3.4+)

## Complete Endpoint List

### Tax Calculation

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v2/taxes` | Calculate sales tax for an order (line items, addresses, shipping) |

### Tax Rates

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/rates/{zip}` | Get tax rates for a location by ZIP/postal code |
| GET | `/v2/summary_rates` | Summarized rates for all regions (useful as fallback cache) |

### Product Categories

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/categories` | List all tax product categories and their tax codes |

### Order Transactions

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/transactions/orders` | List order transactions |
| GET | `/v2/transactions/orders/{id}` | Show a specific order transaction |
| POST | `/v2/transactions/orders` | Create an order transaction |
| PUT | `/v2/transactions/orders/{id}` | Update an order transaction |
| DELETE | `/v2/transactions/orders/{id}` | Delete an order transaction |

### Refund Transactions

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/transactions/refunds` | List refund transactions |
| GET | `/v2/transactions/refunds/{id}` | Show a specific refund transaction |
| POST | `/v2/transactions/refunds` | Create a refund transaction |
| PUT | `/v2/transactions/refunds/{id}` | Update a refund transaction |
| DELETE | `/v2/transactions/refunds/{id}` | Delete a refund transaction |

### Customers

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/customers` | List customers |
| GET | `/v2/customers/{id}` | Show a specific customer |
| POST | `/v2/customers` | Create a customer (with exemption type) |
| PUT | `/v2/customers/{id}` | Update a customer |
| DELETE | `/v2/customers/{id}` | Delete a customer |

### Nexus

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v2/nexus/regions` | List your nexus regions |

### Validation

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v2/addresses/validate` | Validate a US address (via USPS) |
| GET | `/v2/validation` | Validate a VAT number |

## Billing Model

- Each call to `/v2/taxes` or `/v2/rates` counts as a **transaction** against your monthly plan limit
- Calls to Transaction endpoints (orders/refunds CRUD) do **NOT** count toward your limit
- Professional plan required for API access (10,000 calls/minute rate limit)

## What We'd Need to Replicate

The critical endpoints for our use case are:
1. **Tax calculation** (`/v2/taxes`) -- only needed for non-Amazon channels
2. **Rate lookups** (`/v2/rates/{zip}`) -- can be replaced with free APIs
3. **Transaction storage** (orders/refunds CRUD) -- our own database
4. **Nexus regions** -- our own tracking logic
5. **Categories** -- product taxability mapping

## Sources
- [TaxJar API Reference](https://developers.taxjar.com/api/reference/)
- [TaxJar Python Client (GitHub)](https://github.com/taxjar/taxjar-python)
