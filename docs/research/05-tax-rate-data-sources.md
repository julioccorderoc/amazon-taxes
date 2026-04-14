# Tax Rate Data Sources

> A comprehensive catalog of free, open-source, and paid data sources for US sales tax rates. Key finding: **no mature open-source tax engine exists**, but several free/cheap rate APIs and government data sources are available.

## Government-Provided Data

### Streamlined Sales Tax (SST) Rate & Boundary Files

The SST project (24 member states) requires each member to publish rate and boundary files:

**Member states:** AR, GA, IN, IA, KS, KY, MI, MN, NE, NV, NJ, NC, ND, OH, OK, RI, SD, TN (associate), UT, VT, WA, WV, WI, WY

- **Format:** CSV (comma-delimited), no header rows
- **Updated:** Quarterly (posted first day of the month before each quarter)
- **Boundary file:** Maps ZIP codes (5 or 9 digit) to jurisdiction FIPS codes
- **Rate file:** Maps FIPS codes to tax rates
- **Cost:** Free
- **URL:** [streamlinedsalestax.org](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)

### Individual State Databases

- **Washington State:** Downloadable CSV rate/boundary files, updated quarterly. Also offers a **sales tax rate library with source code** (Apache 2.0 license)
- **Alabama:** Monthly-updated CSV with local city and county rates
- Other states provide data through their Departments of Revenue (varies in format and accessibility)

## Free / Freemium Commercial APIs

| Provider | Free Tier | Paid Tier | Coverage |
|---|---|---|---|
| **zip.tax** | 100 calls/month (Starter, no credit card) | Growth $29/mo, Pro $39/mo | Address-level US rates |
| **API Ninjas Sales Tax** | Free tier (limits unspecified) | $39/mo+ | ZIP/city/state breakdown |
| **Avalara TaxRates** | Free CSV downloads by state (email delivery) | AvaTax from ~$5K/yr | State-level only in free tier |
| **TaxCloud** | **Free in 24 SST states** (as Certified Service Provider) | $39-45/filing for non-SST states | Full calculation + filing |

### TaxCloud: The Standout Option

TaxCloud is a **Certified Service Provider (CSP)** under SST, meaning it offers **free sales tax calculation, filing, and remittance** in all 24 SST member states. This is subsidized by the states themselves.

- Free services include: registration, calculation, filing, remittance, audit support, exemption certificate processing
- API requires Premium plan
- Non-SST states are not free ($39-$45/filing)

## Open Source Projects

**There are NO mature, production-ready open-source US sales tax engines.**

| Project | Language | Stars | Status |
|---|---|---|---|
| `mikesparr/us-sales-tax-rates` | Python/Flask | 7 | Prototype (2 commits) |
| `dirk/sales_tax` | Ruby | ~20 | Wrapper for Avalara's free data |
| `valeriansaliou/node-sales-tax` | Node.js | ~200 | EU-focused (VAT/GST), basic US |
| `MirzaAreebBaig/Woocommerce-US-ZipCodes-TaxRates` | CSV/PHP | ~10 | Static Avalara snapshot |

TaxJar and Avalara client libraries (Python, Ruby, etc.) are open source but are **API wrappers** that require paid subscriptions.

**Bottom line:** The data maintenance burden (681 rate changes/year, 335 new jurisdictions) makes a community open-source tax engine impractical.

## Data Quality Comparison

| Source | Accuracy Level | Update Frequency | Cost |
|---|---|---|---|
| SST Files | ZIP-level (24 states only) | Quarterly | Free |
| zip.tax | Address-level (all states) | Continuous | $0-39/mo |
| SalesTaxHandbook | ZIP-level (all states) | Monthly | $60/mo |
| Avalara Free | State-level only | Monthly | Free |
| TaxCloud | Address-level (all states) | Continuous | Free (SST) / paid |

## Sources
- [SST Rate and Boundary Files](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)
- [zip.tax Sales Tax API](https://www.zip.tax/)
- [TaxCloud CSP Details](https://taxcloud.com/streamlined-sales-tax-csp-provider/)
- [Avalara Free Tax Rate Downloads](https://www.avalara.com/taxrates/en/download-tax-tables.html)
- [Washington State Tax Rate Library](https://dor.wa.gov/washington-sales-tax-rate-library-source-code)
- [SalesTaxHandbook Data Downloads](https://www.salestaxhandbook.com/data)
