# TaxJar Overview

> TaxJar (taxjar.com) is a cloud-based sales tax compliance platform, acquired by Stripe in April 2021. It automates the full sales tax lifecycle across 11,000+ US jurisdictions.

## Core Features

### Real-Time Tax Calculation
- Sub-20ms response times for tax lookups
- Rooftop-level accuracy using full street address, city, zip+4, and state
- Automatically applies origin-based vs. destination-based sourcing rules per state
- Product-specific tax rates via tax category codes (e.g., clothing exempt in some states, SaaS taxable in others)
- 99.999% historical uptime

### AutoFile (Automated Filing & Remittance)
- Automatically prepares, submits, and remits sales tax returns to every enrolled state
- Covers all US sales tax states except Alaska
- Claims 100% on-time filing rate
- Tracks due dates across all jurisdictions

### Nexus Insights Dashboard
- Monitors economic nexus thresholds in real time across all states
- Alerts when approaching nexus in a new state
- Tracks both physical nexus (e.g., FBA warehouse inventory) and economic nexus (revenue/transaction thresholds)

### Multi-Channel Reporting
- Unifies orders from Amazon, Shopify, WooCommerce, and other channels into a single dashboard
- State-by-state breakdown with city, county, and special district detail
- Distinguishes marketplace facilitator-collected tax from seller-collected tax
- Expected Sales Tax Report shows what should have been collected vs. what was collected

### Additional Services
- Sales tax registration assistance ($299 per new state on the Professional plan)
- Address validation (uses USPS database, free to use)
- VAT number validation
- 10 team user seats per account

## Pricing

### Subscription Plans

| | Starter | Professional |
|---|---|---|
| Monthly price | $39/mo (starts at) | $99/mo (starts at) |
| Annual discount | 10%+ off | 10%+ off |
| Order volume | Up to 200 orders/mo | Scales beyond 200 |
| Data integrations | Up to 3 | Up to 10 |
| API access | No | Yes (10,000 calls/minute) |
| AutoFile credits/year | 2 | 4 |
| Additional AutoFile | $50/filing | $55/filing |
| Support | Email only | Email + phone + dedicated CSM |

### AutoFile Bundle Pricing (Annual Subscribers Only)

| Bundle | Starter Plan | Professional Plan |
|---|---|---|
| 25 filings | $1,125 ($45/ea) | $1,250 ($50/ea) |
| 50 filings | $2,225 ($44.50/ea) | $2,500 ($50/ea) |
| 100 filings | $4,500 ($45/ea) | $5,000 ($50/ea) |
| Unlimited (540 credits) | $10,000 | $12,000 |

### Real-World Cost Example

A business filing monthly in 15 states on Starter (2 free filings/year):
- $39/mo subscription + (180 - 2) x $50 = **$9,368/year**

With unlimited annual bundle on Professional:
- $99 x 12 + $12,000 = **$13,188/year**

## Known Pain Points (Post-Stripe Acquisition)

### Support Quality Decline
- **Trustpilot rating: 2.2/5** (70% one-star reviews)
- Phone support goes to voicemail; callbacks rarely happen
- Email responses take 3-5 days; escalations take weeks
- Support agents lack specialized tax knowledge post-layoffs (45-55 employees cut mid-2022)

### Accuracy Concerns
- Reports of incorrect tax rate calculations in specific states
- AutoFile has been reported to remit more money than collected, with no pre-filing alert
- Users report TaxJar occasionally stops collecting tax without notification

### Post-Acquisition Drift
- Non-Stripe integrations (BigCommerce, Magento, NetSuite) in "maintenance mode"
- NetSuite integration discontinued for new users
- Independent affiliate/partner program terminated (April 2024)
- Roadmap subordinated to Stripe's "Global Revenue Management" strategy

### Integration Issues
- Shopify app assumes USD (breaks for other currencies)
- No sandbox connection for testing -- all testing pollutes live data
- WooCommerce plugin reported as non-functional by some users

## Sources
- [TaxJar Homepage](https://www.taxjar.com/)
- [TaxJar Pricing](https://www.taxjar.com/pricing)
- [TaxJar Reviews - Trustpilot](https://www.trustpilot.com/review/www.taxjar.com)
- [Kintsugi: Is TaxJar Still Right for You in 2026?](https://www.trykintsugi.com/blog/is-taxjar-still-right-for-you-in-2026-what-the-stripe-acquisition-changed)
