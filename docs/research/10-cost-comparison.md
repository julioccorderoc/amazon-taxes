# Cost Comparison: TaxJar vs. DIY Alternatives

This document provides a detailed side-by-side cost analysis of TaxJar versus building a DIY sales tax compliance pipeline. All costs are based on publicly available pricing as of early 2026 and may vary based on plan changes, negotiated rates, or volume discounts.

---

## NCL's Actual TaxJar Costs (From Account Data)

### Current Plan: Basic 5K (Annual)

| Item | Cost |
|---|---|
| Annual subscription | $528/year |
| Included transactions | 5,000/month |
| Actual monthly volume | 6,000-9,000 (always in flex) |
| Flex fee | $50/month, every month |
| AutoFile usage | **$0 (4 credits available, zero used in past year)** |

### Actual Annual Spend

| Item | Annual Cost |
|---|---|
| Subscription | $528 |
| Flex fees (12 x $50) | $600 |
| AutoFile | $0 |
| **Total current** | **$1,128/year (~$94/month)** |

### After October 2026 Price Increase

TaxJar announced pricing changes effective October 1, 2026 — their first increase in 6+ years:
- Subscription: $528/year -> **$999/year** (+89%)
- AutoFile: $30/filing -> **$50/filing**
- 4 additional free AutoFile credits added as goodwill

| Item | Annual Cost |
|---|---|
| Subscription | $999 |
| Flex fees (12 x $50, assuming unchanged) | $600 |
| AutoFile | $0 (still not using it) |
| **Total after increase** | **$1,599/year (~$133/month)** |

### What NCL Actually Gets from TaxJar

Since AutoFile is not being used, TaxJar currently provides:
1. **Transaction aggregation** — pulling Amazon order data into a dashboard
2. **Nexus monitoring** — tracking which states have nexus (FBA inventory + economic)
3. **Tax reporting** — state-by-state breakdown of collected tax
4. Filing is handled separately (manually or via CPA — TBD)

> **Key question to answer:** How are we currently filing? Manually? CPA? Not filing in some states?

---

## Generic TaxJar Cost Scenarios (For Reference)

### Scenario: Amazon Seller Filing in 10-15 States

**TaxJar Starter Plan:**
- Subscription: $39/mo = $468/year
- AutoFile: 2 free credits, then $50/filing
- Filing 12 states monthly: (144 - 2) x $50 = $7,100/year
- **Total: ~$7,568/year**

**TaxJar Professional Plan:**
- Subscription: $99/mo = $1,188/year
- AutoFile: 4 free credits, then $55/filing
- Filing 12 states monthly: (144 - 4) x $55 = $7,700/year
- **Total: ~$8,888/year**

**TaxJar Professional + Unlimited Bundle:**
- Subscription: $99 x 12 = $1,188
- Unlimited AutoFile bundle: $12,000
- **Total: $13,188/year**

> Note: The unlimited bundle only makes sense if you are filing in a large number of states. At $50-$55/filing, the crossover point where unlimited becomes cheaper than pay-per-filing is roughly 218-240 filings per year (about 18-20 states filed monthly).

### Scenario: Fewer States (5 States Monthly Filing)
- Starter: $468 + (60 - 2) x $50 = **$3,368/year**
- Professional: $1,188 + (60 - 4) x $55 = **$4,268/year**

### Scenario: Mixed Filing Frequency (5 Monthly, 5 Quarterly)
- Starter: $468 + ((60 + 20) - 2) x $50 = **$4,368/year**
- Professional: $1,188 + ((60 + 20) - 4) x $55 = **$5,368/year**

---

## DIY Alternative Costs

### Option 1: Amazon SP-API + TaxCloud (Recommended)

| Item | Annual Cost |
|---|---|
| Amazon SP-API access | **$0 (already paying for it -- sunk cost)** |
| TaxCloud filing (24 SST states) | $0 (free as CSP) |
| TaxCloud filing (non-SST states, ~10 states x 12 months) | $4,680-$5,400 |
| Development time (one-time) | Internal engineering |
| Maintenance time | ~2-4 hrs/month |
| **Total recurring (NCL-specific)** | **$0-$5,400/year** |

> **NCL note:** Since we already have SP-API access, the data pipeline costs nothing beyond development time. If we don't need TaxCloud filing (boss + freelancer file manually), the recurring software cost could be **$0/year**.

TaxCloud is a Certified Service Provider (CSP) under the Streamlined Sales Tax (SST) agreement. This means it receives compensation from SST-member states to provide free tax calculation and filing services for those 24 states. For non-SST states, TaxCloud charges per-filing fees comparable to (but often slightly lower than) TaxJar.

### Option 2: Amazon SP-API + Manual Filing

| Item | Annual Cost |
|---|---|
| Amazon SP-API access | $1,400 |
| Filing time (15-30 min per state per period) | Staff time |
| No software filing costs | $0 |
| **Total recurring** | **$1,400/year + staff time** |

Manual filing means logging into each state's tax portal and entering sales/tax data by hand. For 12 states monthly, this is 3-6 hours of staff time per month. At $25/hr, that adds $900-$1,800/year in labor.

### Option 3: Amazon SP-API + CPA Filing

| Item | Annual Cost |
|---|---|
| Amazon SP-API access | $1,400 |
| CPA filing ($25-75/state/period, 12 states monthly) | $3,600-$10,800 |
| **Total recurring** | **$5,000-$12,200/year** |

CPA filing outsources the compliance risk to a professional. Rates vary widely by firm, state complexity, and volume. Many CPAs charge less for quarterly filers and more for states with local jurisdiction breakdowns (e.g., Colorado, Louisiana).

### Option 4: zip.tax API + Manual Everything

| Item | Annual Cost |
|---|---|
| zip.tax Pro (for non-Amazon channels) | $480 |
| No SP-API (use Seller Central manual reports) | $0 |
| Manual filing | Staff time |
| **Total recurring** | **$480/year + staff time** |

This is the lowest-cost option but also the most labor-intensive. It relies on manually downloading reports from Amazon Seller Central instead of using the SP-API, and uses zip.tax only if you need rate lookups for non-marketplace channels (e.g., Shopify, direct website sales).

---

## Comparison Matrix

| Criteria | TaxJar Starter | TaxJar Professional | TaxJar Pro + Unlimited | DIY: SP-API + TaxCloud | DIY: SP-API + Manual | DIY: SP-API + CPA | DIY: zip.tax + Manual | Avalara AvaTax |
|---|---|---|---|---|---|---|---|---|
| **Annual Software Cost** | $468 | $1,188 | $1,188 | $1,400 | $1,400 | $1,400 | $480 | $2,400-$12,000+ |
| **Filing Cost (12 states/mo)** | $7,100 | $7,700 | $12,000 (bundled) | $0-$5,400 | $0 (staff time) | $3,600-$10,800 | $0 (staff time) | $3,600-$8,400 |
| **Total Annual Cost** | ~$7,568 | ~$8,888 | $13,188 | $1,400-$6,800 | $1,400 + labor | $5,000-$12,200 | $480 + labor | $6,000-$20,000+ |
| **Tax Calculation Included** | Yes | Yes | Yes | Yes (via TaxCloud) | No (Amazon handles it) | No (Amazon handles it) | Yes (zip.tax rates) | Yes |
| **Auto-Filing Included** | Yes (paid per filing) | Yes (paid per filing) | Yes (unlimited) | Partial (free SST, paid non-SST) | No | No (CPA handles) | No | Yes (paid per filing) |
| **Nexus Monitoring** | Basic | Advanced | Advanced | No | No | No | No | Yes |
| **Multi-Channel Support** | Yes | Yes | Yes | Partial (Amazon-focused) | No | No | Partial (with zip.tax) | Yes |
| **Engineering Effort** | None | None | None | 2-4 weeks setup | 2-4 weeks setup | 1-2 weeks setup | 1 week setup | Low-Medium |
| **Maintenance Burden** | None | None | None | 2-4 hrs/month | 2-4 hrs/month + filing time | 2-4 hrs/month | Filing time only | Low |

### Notes on Avalara AvaTax
Avalara is included for reference as TaxJar's main enterprise competitor. Pricing is opaque and varies significantly by contract. Avalara tends to target mid-market and enterprise clients, with annual contracts often starting at $6,000-$12,000+ for AvaTax and additional fees for filing (Avalara Returns). It is generally more expensive than TaxJar for small-to-mid sellers but offers deeper ERP integrations and more comprehensive compliance tooling.

---

## Break-Even Analysis

### Key Variables
- **One-time development cost:** 2-4 weeks of engineering time
  - At $60/hr internal rate: $4,800-$9,600
  - At $100/hr contractor rate: $8,000-$16,000
- **Ongoing maintenance:** 2-4 hours/month = $1,440-$4,800/year (at $60-$100/hr)

### Break-Even Calculation: DIY SP-API + TaxCloud vs. TaxJar Starter

| | TaxJar Starter | DIY SP-API + TaxCloud |
|---|---|---|
| Year 1 (incl. dev cost) | $7,568 | $6,800 + $7,200 dev = $14,000 |
| Year 2 | $7,568 | $6,800 |
| Year 3 | $7,568 | $6,800 |
| **3-Year Total** | **$22,704** | **$27,600** |

At the high end of development cost with 12-state filing (most states non-SST), the DIY option breaks even around **month 18-24**.

### Break-Even Calculation: DIY SP-API + TaxCloud vs. TaxJar Starter (Many SST States)

If most of your filing states are SST-member states (where TaxCloud files for free):

| | TaxJar Starter | DIY SP-API + TaxCloud |
|---|---|---|
| Year 1 (incl. dev cost) | $7,568 | $1,400 + $7,200 dev = $8,600 |
| Year 2 | $7,568 | $1,400 |
| Year 3 | $7,568 | $1,400 |
| **3-Year Total** | **$22,704** | **$11,400** |

In this scenario, DIY breaks even in **2-4 months** and saves over $11,000 across three years.

### Break-Even Sensitivity by Filing Volume

| Monthly Filing States | TaxJar Starter/yr | DIY SP-API + TaxCloud/yr | Annual Savings | Break-Even (months) |
|---|---|---|---|---|
| 5 (mostly SST) | $3,368 | $1,400 | $1,968 | 4-6 |
| 5 (mixed) | $3,368 | $3,400 | -$32 | Never (comparable) |
| 12 (mostly SST) | $7,568 | $1,400 | $6,168 | 1-2 |
| 12 (mixed) | $7,568 | $4,800 | $2,768 | 3-5 |
| 15 (mostly SST) | $9,368 | $1,400 | $7,968 | 1-2 |
| 15 (mixed) | $9,368 | $6,100 | $3,268 | 2-4 |

> "Mostly SST" assumes 80%+ of filing states are SST members. "Mixed" assumes roughly 50/50 SST vs non-SST.

---

## Key Savings Insight

The biggest savings come from three factors:

### 1. TaxCloud's Free Filing in SST States
TaxCloud, as a Certified Service Provider, files in 24 SST-member states at no cost. This alone eliminates $50-$55 per filing for each SST state you sell into. For a seller filing monthly in 10 SST states, this saves **$6,000-$6,600/year** compared to TaxJar's per-filing fees.

SST-member states include: Arkansas, Georgia, Indiana, Iowa, Kansas, Kentucky, Michigan, Minnesota, Nebraska, Nevada, New Jersey, North Carolina, North Dakota, Ohio, Oklahoma, Rhode Island, South Dakota, Tennessee, Utah, Vermont, Washington, West Virginia, Wisconsin, and Wyoming.

### 2. Amazon Already Handles Tax Calculation
As a marketplace facilitator, Amazon calculates, collects, and remits sales tax on behalf of sellers in all states with marketplace facilitator laws (which is now all states with a sales tax). This means you do **not** need a separate tax rate calculation API (like TaxJar's SmartCalcs or Avalara's AvaTax) for Amazon marketplace sales. The SP-API provides the transaction data with taxes already computed. This eliminates the primary value proposition of TaxJar's calculation engine for Amazon-only sellers.

### 3. Building a Simple Python Pipeline vs. Paying TaxJar Subscription
A straightforward Python script that pulls order data from Amazon's SP-API, aggregates it by state/jurisdiction, and formats it for filing can be built in 2-4 weeks. The maintenance burden is low (2-4 hours/month for monitoring and handling edge cases). Compared to $468-$1,188/year in TaxJar subscription fees alone (before filing costs), the software cost drops to effectively zero after the initial development investment.

---

## Risk Factors

### Engineering Risk
- **Upfront investment:** 2-4 weeks of engineering time is a real cost that must be budgeted.
- **Technical debt:** The SP-API integration requires maintaining API credentials, handling rate limits, and adapting to Amazon's API changes (which happen periodically).
- **Complexity creep:** Multi-channel sellers (Amazon + Shopify + direct) will find the DIY solution grows in complexity. TaxJar handles multi-channel aggregation natively.

### Compliance Risk
- **Rule changes:** Sales tax rules change frequently. States adjust rates, modify product taxability rules, change filing thresholds, and update return forms. TaxJar and Avalara dedicate teams to tracking these changes. A DIY solution requires someone to monitor and implement updates.
- **Jurisdiction accuracy:** Some states (notably Colorado, Alabama, and Louisiana) have home-rule jurisdictions where local tax authorities set their own rules independently. Getting jurisdiction-level data right is challenging without a dedicated tax data provider.
- **Penalty exposure:** Filing errors can result in penalties and interest. TaxJar and TaxCloud typically provide error resolution support. A DIY system puts the burden on you.

### Audit Risk
- **No audit support:** TaxJar offers audit support as part of its Professional plan. TaxCloud provides some audit defense for SST-state filings. A fully manual DIY approach provides no third-party audit support.
- **Record-keeping:** Tax authorities may audit 3-7 years of records. Whatever system you build must maintain complete, auditable records for this period.

### Operational Risk
- **Staff turnover:** If the DIY system is built and maintained by one person, their departure creates a knowledge gap. Document everything.
- **Scalability:** Adding new sales channels, new states, or handling high-volume periods (Q4 holiday season) may stress a homegrown system.
- **Time cost:** The "free" DIY approach still costs staff time. A business owner's time filing returns manually is time not spent growing the business.

---

## Bottom Line Recommendation

For an Amazon seller filing in 10-15 states:

| Metric | TaxJar | DIY with TaxCloud |
|---|---|---|
| **Annual cost** | $7,500-$13,000/year | $1,400-$6,800/year |
| **Potential savings** | -- | $1,000-$11,000/year |
| **Break-even on development** | -- | 2-6 months |
| **Effort level** | Set and forget | Moderate (2-4 hrs/month) |
| **Best for** | Multi-channel sellers wanting hands-off compliance | Amazon-focused sellers comfortable with light engineering |

### When to Choose TaxJar (or Avalara)
- You sell on multiple channels (Amazon + Shopify + eBay + direct site) and need unified reporting.
- You have no engineering resources and need a turnkey solution.
- You value audit support and compliance guarantees.
- Your filing volume is low enough that the per-filing costs are manageable.

### When to Choose DIY
- You are primarily an Amazon seller (Amazon handles tax calculation).
- You have access to engineering resources (internal or contracted).
- Most of your filing states are SST members (TaxCloud files for free).
- You want to reduce a $7,500-$13,000/year expense to $1,400-$6,800/year.
- You are comfortable with the maintenance and compliance monitoring burden.

### Recommended Path
1. Start with **SP-API + TaxCloud** for Amazon marketplace sales.
2. Use TaxCloud's free SST-state filing to handle the majority of states.
3. Build a simple Python pipeline to aggregate SP-API data and prepare TaxCloud-compatible filing data.
4. For non-SST states, evaluate whether TaxCloud's paid filing or manual filing is more cost-effective.
5. If you add non-Amazon channels later, re-evaluate whether a full-service provider (TaxJar/Avalara) becomes justified.

---

## Sources

- TaxJar pricing: https://www.taxjar.com/pricing (retrieved 2026)
- TaxCloud CSP program: https://taxcloud.com (SST Certified Service Provider)
- Streamlined Sales Tax member states: https://www.streamlinedsalestax.org/
- Amazon SP-API documentation: https://developer-docs.amazon.com/sp-api/
- Amazon Marketplace Facilitator laws: https://www.amazon.com/gp/help/customer/display.html?nodeId=202036190
- zip.tax API pricing: https://zip.tax/pricing
- Avalara AvaTax pricing: https://www.avalara.com/us/en/products/calculations.html
- IRS record retention guidelines: https://www.irs.gov/businesses/small-businesses-self-employed/how-long-should-i-keep-records
