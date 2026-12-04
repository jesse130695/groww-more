# Phase 2 — Chunk report

**6,068 chunks** · average 142 words · longest 420 words · 2,835 text, 3,141 table, 92 factsheet

## Strategy
- **Section-based:** text grouped under each document's own headings; a fact is never cut in half.
- **Long sections:** split at sentence boundaries, ~400 words, ~50-word overlap.
- **Tables:** one chunk per row group, written `Scheme | Field | Value` (cleaner than plain text).
- **Factsheets:** only pages about our 15 schemes, each tagged with its scheme.
- **Topic tags:** synonym patterns so differently worded facts are still found (e.g. HDFC never says "lock-in").

## Topic coverage per scheme (number of chunks tagged)

| Scheme | Exit load | Min. investment | Benchmark | Riskometer | Lock-in |
|---|---|---|---|---|---|
| HDFC ELSS - Tax Saver Fund | 13 | 8 | 25 | 10 | 8 |
| HDFC Flexi Cap Fund | 13 | 6 | 33 | 14 | 4 |
| HDFC Large Cap Fund | 18 | 8 | 32 | 11 | 6 |
| HDFC Liquid Fund | 18 | 10 | 32 | 20 | 7 |
| HDFC Nifty 50 Index Fund | 14 | 7 | 41 | 9 | 5 |
| ICICI Prudential ELSS - Tax Saver Fund | 13 | 16 | 36 | 11 | 13 |
| ICICI Prudential Flexi Cap Fund | 10 | 18 | 37 | 10 | 0 |
| ICICI Prudential Large Cap Fund | 17 | 25 | 29 | 11 | 2 |
| ICICI Prudential Liquid Fund | 19 | 17 | 33 | 17 | 0 |
| ICICI Prudential Nifty 50 Index Fund | 10 | 11 | 19 | 4 | 0 |
| SBI ELSS Tax Saver Fund | 18 | 28 | 29 | 11 | 27 |
| SBI Flexicap Fund | 26 | 36 | 25 | 10 | 2 |
| SBI Large Cap Fund | 26 | 40 | 25 | 10 | 2 |
| SBI Liquid Fund | 24 | 43 | 24 | 11 | 2 |
| SBI Nifty Index Fund | 25 | 38 | 32 | 8 | 2 |

## Example 1 — same fact, plain text vs table chunk (SBI Flexicap KIM, page 9)

**Plain text from the PDF** (words broken across lines):
```
of Continuous Offer
the scheme
(i) Load Exit Load: For exit on or before 30 days from the date of allotment - 0.10%
Structur For exit after 30 days from the date of allotment- Nil
e
The AMC reserves the right to modify / change the load str
```

**Table chunk** `sbi-flexicap-fund-kim::expenses-of-the-scheme-i-load-structur-e::0` · topics: exit_load, expense_ratio
```
SBI Flexicap Fund | Expenses of the scheme (i) Load Structur e (ii) Recurrin g expenses | … Exit Load: For exit on or before 30 days from the date of allotment - 0.10% For exit after 30 days from the date of allotment- Nil The AMC reserves the right to modify / 
```

## Example 2 — lock-in found without the word "lock-in" (HDFC ELSS KIM)

`hdfc-elss-tax-saver-fund-kim::scheme-specific-risk-factors::0` · topics: lock_in
```
Scheme Specific Risk Factors: Units of the Scheme cannot be assigned/transferred/pledged/redeemed/switched out until completion of three years from the date of allotment of the respective Units. (i) Risk factors associated with investing in equities and equity related instruments - Price Risk: Equit
```

## Known gap
HDFC Nifty 50 Index Fund and SBI Nifty Index Fund have no scheme page in their AMC's October factsheet (HDFC lists the fund only on returns pages, which are not used). Both are answered from their KIM and SID.