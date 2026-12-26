# Evidence-first industry classification (v0.2.1)

The public engine ships generic group definitions, original keyword rules and fictional examples, not a third-party company-to-industry dataset. The method below helps researchers compile their own mappings without copying a provider's proprietary selection or arrangement. It is a process for reducing risk, not a guarantee of legality or an independent factual review.

## 1. Collect only authorized evidence

Start with company identifiers you are allowed to use and independently research each company's core activity from its own public filings, issuer website, or other authorized research/data. Write a short factual description in your own words and record the reporting period, exact source reference and verification date. Do not copy proprietary stock lists, descriptions, sector database mappings, screenshots, proprietary analytics, or licensed price data into this repository. Public availability does not itself authorize redistribution.

For a company with multiple activities, enter non-overlapping revenue segment percentages for the same reporting period. For financial businesses, ensure that the chosen revenue basis is consistent and meaningful; where it is not, leave the share blank and review manually. Do not fabricate percentages. If no single activity dominates, keep the company unclassified or manually review with a documented, defensible rationale.

## 2. Evidence CSV (private)

Copy `examples/evidence_template.csv` to `private_data/evidence.csv`. Each row represents one business activity, not a ready-made provider classification.

| Field | Required meaning |
|---|---|
| symbol | Exchange identifier, without private account data |
| activity_summary | Your own factual description of the segment, not copied text |
| revenue_pct | Percentage of company revenue for that segment; blank when unknown |
| period_end | Reporting period end (YYYY-MM-DD) |
| source_type | issuer_filing, issuer_website, own_research, authorized_data |
| source_ref | Filing URL or document/page reference that supports the factual description |
| verified_on | Date you reviewed the evidence (YYYY-MM-DD) |
| rights_basis | own_factual_summary or authorized_local_use |
| rights_note | Specific rationale/permission scope for your local analysis |

`fictional_demo` is reserved for the invented DEMO_ test records. Unrecognized source/rights types, missing provenance, invalid percentages, inconsistent reporting periods and duplicates are rejected. The program does not read or verify those linked resources; the analyst is responsible for evidence and permissions. Do not put API keys or restricted report excerpts into evidence fields.

## 3. Generate suggestions

```bash
python classify.py suggest --evidence private_data/evidence.csv
```

The original [rules catalog](../data/classification_rules.csv) covers all 81 groups and matches ordinary phrases describing business activities. A candidate primary group is suggested only when:

- The evidence accounts for approximately 100% of revenue (99.5–100.5%, to tolerate small rounding differences).
- No activity has conflicting primary-group keywords.
- A single primary group accounts for strictly more than 50% of total company revenue.

The operator must review every suggestion. A theme match is just a candidate, not proof of material exposure; it requires independent evidence and review. No automated suggestion is considered approved. Missing percentages, multiple possible industries, no dominant industry, or unmatched activities stay in the review queue.

Outputs: `private_data/classification/suggestions.csv` and `reviews.draft.csv`. An existing draft will not be overwritten. Copy the draft to `private_data/reviews.csv` and complete the review.

## 4. Review and approve

Every stock may belong to exactly one of the 77 primary groups and optionally any of the four theme groups. Check the factual basis and the permission for your intended local use. Set `review_status` to approved, pending or excluded; only approved records enter the mapping. Fill the review date, reviewer and reason for all approvals; confirm each theme in the rationale. If manually overriding the suggestion, record why the alternative is more accurate. Do not guess or approve a stock solely because a third-party platform listed it.

```bash
python classify.py build --evidence private_data/evidence.csv --reviews private_data/reviews.csv
```

The resulting `memberships.csv` is compatible with v0.2's rotation engine. `audit.json` preserves source references, rights declarations, review rationale, dates and SHA-256 digests of the evidence, reviews and rules. Pending or excluded stocks are listed in `excluded.csv`. These are local research artifacts and must not be committed.

## 5. Analyze authorized price data

```bash
python rotation.py --prices private_data/prices.csv --memberships private_data/classification/memberships.csv --out research
```

Actual price/volume access and data license are separate from company classification. Always use appropriately licensed data. The dashboard will indicate missing coverage rather than fabricate stock assignments or prices.

## Offline fictional example

```bash
python classify.py suggest --evidence examples/fictional_evidence.csv --out private_data/fictional_demo
python classify.py build --evidence examples/fictional_evidence.csv --reviews examples/fictional_reviews.csv --out private_data/fictional_demo
```

Two fictional companies pass the example human reviews and two are withheld. No real companies or prices are bundled by this example.

## Publishing

Keep all evidence, market data, stock mappings, provider credentials and results in ignored private directories. Run `python check_public_data.py` after staging changes and inspect the actual diff. Git ignores and filename checks are additional precautions, not complete security or rights enforcement. They cannot inspect every possible file or certify that data is lawful. Before any future public real-data release, independently confirm the rights and scope of the license or obtain written permission.

NSE's published [industry classification overview](https://www.niftyindices.com/resources/industry-classification) is useful general context; it is not a grant of redistribution rights. Read the applicable provider terms and seek legal advice if the permitted use is uncertain.
