# Phase 7 — Facts table review

15 schemes × 9 fields = 135 rows. Every value traces to an official document page (quote stored in `data/facts.json`).

| Method | Rows |
|---|---|
| LLM extraction, quote verified in source | 84 |
| OCR of the official riskometer image | 15 |
| Official AMC scheme page (read 4 Dec 2026) | 3 |
| Manual review against the PDF page | 14 |
| Not applicable | 12 |
| Not found in the documents | 7 |

## Corrections made in manual review
Values that passed the automatic quote check but were wrong or misleading:

| Scheme | Field | Automatic value | Corrected value | Reason |
|---|---|---|---|---|
| SBI Large Cap | Min SIP | ₹3,000 | Monthly ₹1,000 (6 instalments) or ₹500 (12) | ₹3,000 is the semi-annual SIP minimum |
| SBI Nifty Index | Min SIP | Weekly ₹1,000 | Monthly ₹1,000 (6) or ₹500 (12) | Weekly figure, not monthly |
| ICICI ELSS / Flexi Cap / Liquid | AUM | Sep 2025 figures from 2025 KIMs | 31 Oct 2026 factsheet figures | Stale |
| ICICI Large Cap | Exit load | (KIM Oct 2025: 1% within 1 year) | 1% within 1 month; Nil after | Newer SID (16 Nov 2026) wins |
| ICICI Flexi Cap | Min SIP | ₹250 Choti SIP | Monthly ₹100 (6 instalments) | Choti SIP is a special variant |
| ICICI Nifty 50 Index | Min SIP | quote about lump-sum purchase | Monthly ₹100 (6 instalments) | Wrong quote |
| HDFC Liquid | Exit load | garbled table header | Day 1 0.0070% … Day 6 0.0045%, Day 7 onwards Nil | Read from KIM table rows |
| SBI Nifty Index | Benchmark | Nifty 50 | Nifty 50 TRI | KIM wording |

## Not stated in our documents (shown as "See factsheet" with the AMC factsheet link)
- HDFC Nifty 50 Index Fund — aum
- ICICI Prudential Liquid Fund — expense_ratio
- ICICI Prudential Nifty 50 Index Fund — expense_ratio
- ICICI Prudential Nifty 50 Index Fund — aum
- SBI ELSS Tax Saver Fund — expense_ratio
- SBI Nifty Index Fund — expense_ratio
- SBI Nifty Index Fund — aum

## Full table

| Scheme | Category | Benchmark | Riskometer | Expense ratio (Direct) | Exit load | Min SIP | Min lump sum | Lock-in | AUM |
|---|---|---|---|---|---|---|---|---|---|
| HDFC ELSS - Tax Saver Fund | Equity Linked Savings Scheme | Nifty 500 Index (TRI) | Very High | 1.08% p.a. | Nil | ₹500 | ₹500 | 3 years from the date of allotment | ₹15,108.43 Cr as on 31 Oct 2026 |
| HDFC Flexi Cap Fund | Flexi Cap Fund | NIFTY 500 Index (TRI) | Very High | 0.70% p.a. | 1.00% if redeemed/switched out within 1 year of allotment; N | ₹100/- and any amount thereafter | ₹100/- and any amount thereafter | None (no lock-in) | ₹110,441.27 Cr |
| HDFC Large Cap Fund | Large Cap Fund | NIFTY 100 Total Returns Index (TRI) | Very High | 0.99% (as on 31 Oct 2026) | 1.00% if units are redeemed or switched out within 1 year fr | ₹100 | ₹100 | None (no lock-in) | ₹37,466.30 Cr as on October 31, 2026 |
| HDFC Liquid Fund | Liquid Fund | CRISIL Liquid Debt A-I Index | Low To Moderate | 0.20% | Day 1 0.0070%, Day 2 0.0065%, Day 3 0.0060%, Day 4 0.0055%,  | ₹100 | ₹100 | None (no lock-in) | ₹71,083.12Cr as on October 31, 2026 |
| HDFC Nifty 50 Index Fund | Index Fund | Nifty 50 Index (TRI) | Very High | 0.20% p.a. (Direct Plan) | 0.25% if units are redeemed/switched-out within 3 days from  | ₹100 | ₹100/- and any amount thereafter. | None (no lock-in) | — |
| ICICI Prudential ELSS - Tax Saver Fund | Equity Linked Saving Scheme (ELSS) | Nifty 500 TRI | Very High | 0.96% p.a. | Nil | ₹500 (plus in multiple of ₹500) | ₹500 (and above in multiples of ₹500) | 3 years | ₹13,240.76 Cr as on 31 Oct 2026 |
| ICICI Prudential Flexi Cap Fund | Equity Scheme - Flexi cap | BSE 500 TRI | Very High | 0.65% p. a. | 1% of the applicable NAV - If the amount sought to be redeem | Monthly: ₹100 (min. 6 instalments) | ₹500 | None (no lock-in) | ₹25,381.96 Cr as on 31 Oct 2026 |
| ICICI Prudential Large Cap Fund | Large Cap Fund | AMFI Tier I benchmark - NIFTY 100 TRI | Very High | 0.72% p. a. (Direct Plan) | 1% of NAV if redeemed/switched out within 1 month of allotme | Monthly: ₹100 (plus in multiples of ₹1) | ₹100 (and above in multiples of ₹1) | None (no lock-in) | ₹76,895.25 crores |
| ICICI Prudential Liquid Fund | Debt - Liquid Fund | CRISIL Liquid Debt A-I Index | Low To Moderate | — | Day 1 0.0070%, Day 2 0.0065%, Day 3 0.0060%, Day 4 0.0055%,  | ₹99/- (plus in multiple of Re. 1/-) Daily, Weekly, Fortnight | ₹99/- and above | None (no lock-in) | ₹57,671.25 Cr as on 31 Oct 2026 |
| ICICI Prudential Nifty 50 Index Fund | Index Fund | Nifty 50 TRI | Very High | — | Nil | Monthly: ₹100 (min. 6 instalments) | ₹100/- and above in multiple of Re. 1/- | None (no lock-in) | — |
| SBI ELSS Tax Saver Fund | ELSS | BSE 500 TRI Index | Very High | — | Nil | ₹500 (minimum amount for weekly, monthly, daily SIPs) | ₹500 | 3 years | 29,858.97 Cr |
| SBI Flexicap Fund | Equity - Flexi Cap Fund | BSE 500 Index TRI | Very High | 1.24% (Direct Plan) | For exit on or before 30 days from the date of allotment – 0 | ₹1000 & in multiples of Re. 1 thereafter for minimum 6 month | ₹1,000 and in multiples of Re.1 thereafter | None (no lock-in) | ₹21,635.06 Cr as on 30/10/2026 |
| SBI Large Cap Fund | Equity - Large Cap Fund | BSE 100 Index TRI | Very High | 0.89% | For exit within 30 days from the date of allotment - 0.25%;  | Monthly: ₹1,000 (min. 6 instalments) or ₹500 (min. 12 instal | ₹5,000 | None (no lock-in) | 52,416.37 Cr |
| SBI Liquid Fund | Debt - Liquid Fund | NIFTY Liquid Index A-I | Low To Moderate | 0.20% | Day 1 0.0070%, Day 2 0.0065%, Day 3 0.0060%, Day 4 0.0055%,  | ₹1,000 (weekly & monthly) | ₹500 | None (no lock-in) | 90,214.76 Cr as on 30/10/2026 |
| SBI Nifty Index Fund | Index Fund - Equity Fund | Nifty 50 TRI | Very High | — | For exit within 15 days from the date of allotment - 0.20%;  | Monthly: ₹1,000 (min. 6 instalments) or ₹500 (min. 12 instal | ₹5000 | None (no lock-in) | — |
## Compare example: HDFC Flexi Cap Fund vs SBI Flexicap Fund

| Field | HDFC Flexi Cap Fund | SBI Flexicap Fund | Differs |
|---|---|---|---|
| Category | Flexi Cap Fund (25 Nov 2026) | Equity - Flexi Cap Fund (30 Nov 2026) | yes |
| Benchmark | NIFTY 500 Index (TRI) (25 Nov 2026) | BSE 500 Index TRI (30 Nov 2026) | yes |
| Riskometer | Very High (25 Nov 2026) | Very High (30 Nov 2026) |  |
| Expense ratio (Direct plan) | 0.70% p.a. (25 Nov 2026) | 1.24% (Direct Plan) (31 Oct 2026) | yes |
| Exit load | 1.00% if redeemed/switched out within 1 year of allotme (25 Nov 2026) | For exit on or before 30 days from the date of allotmen (30 Nov 2026) | yes |
| Minimum SIP | ₹100/- and any amount thereafter (25 Nov 2026) | ₹1000 & in multiples of Re. 1 thereafter for minimum 6  (30 Nov 2026) | yes |
| Minimum lump sum | ₹100/- and any amount thereafter (25 Nov 2026) | ₹1,000 and in multiples of Re.1 thereafter (30 Nov 2026) | yes |
| Lock-in | None (no lock-in) (—) | None (no lock-in) (—) |  |
| AUM | ₹110,441.27 Cr (31 Oct 2026) | ₹21,635.06 Cr as on 30/10/2026 (31 Oct 2026) | yes |

_Facts from official documents, each with its own date. Expense ratio is for the Direct plan. Returns are not compared; see each fund's factsheet._

## Suggestions and typeahead

Suggestions are generated only for fields the facts table can answer, so a suggestion never leads to "not found".

- Suggested for HDFC Liquid Fund: ['What is the exit load of HDFC Liquid Fund?', 'What is the minimum SIP amount for HDFC Liquid Fund?', 'What is the riskometer level of HDFC Liquid Fund?', 'What is the benchmark of HDFC Liquid Fund?']
- Typing "exit" (SBI Liquid Fund selected): ['What is the exit load of SBI Liquid Fund?']
- Typing "capital gain": ['How do I download my capital-gains statement?']
- Typing "lock" (SBI Liquid Fund selected, no lock-in): []

## Statement guides (`data/statements.json`)
- Capital-gains statement — HDFC MF learner page (last updated 3 Jul 2026)
- CAS — AMFI download-CAS page
- HDFC account statement — HDFC MF Consolidated Account Statement page
- Account statement (any AMC) — AMFI download-CAS page

Every step is taken from its cited page; one unsourced claim ("Detailed CAS lists transactions") was removed. The app never asks for PAN, folio, email or phone.

## How facts are used in answers
- **Facts-first** for values that live only in factsheets or images: actual expense ratio (Direct), AUM, riskometer. SIDs state the *maximum* TER allowed, which retrieval would otherwise surface (the LLM answered "2.10%" for ICICI Large Cap; the actual Direct TER is 0.72%).
- **Fallback** when the LLM is unavailable or its answer fails validation: the checked fact first, then a document sentence.
- **Missing values** (7): the bot says the figure isn't in its documents and links the AMC's factsheet.

**Tests:** 27 Phase 7 tests; 174/174 overall.