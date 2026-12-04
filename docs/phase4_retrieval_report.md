# Phase 4 — Retrieval report

**Method:** scope filter (picked or named scheme) → vector search (bge-small) + BM25 keyword search with document-wording expansion → Reciprocal Rank Fusion → topic/heading/KIM bonuses → performance (returns) chunks dropped → newer document wins within a scheme → not-found below similarity 0.60.

**Tests:** 54/54 — exit load and benchmark for all 15 schemes, lock-in for all 3 ELSS, scheme detection from the question for all 15, exact-term search, no returns chunks, 3 off-topic questions return nothing, average latency < 300 ms.

## Threshold
Off-topic questions scored 0.46–0.57; real questions 0.66–0.89. Not-found threshold set to **0.60**.

## Example: "Can I redeem HDFC ELSS before 3 years?"
Scope detected: **HDFC ELSS - Tax Saver Fund** · topics: lock_in · best similarity 0.786 · 128 ms

| # | Doc | Section | Score | Similarity | Text (start) |
|---|---|---|---|---|---|
| 1 | KIM 2026-11-25 | Scheme Specific Risk Factors | 0.0561 | 0 | Scheme Specific Risk Factors: Units of the Scheme cannot be assigned/transferred/pledged/redeemed/switched out until com |
| 2 | SID 2026-11-25 | Minimum amount for purchase/redemption/s | 0.0477 | 0.738 | HDFC ELSS - Tax Saver Fund / Minimum amount for purchase/redemption/sw itches / Minimum amount for Purchase/Redemption ( |
| 3 | SID 2026-11-25 | 3. Operational issues; or | 0.0464 | 0.722 | the money is not credited within cut-off time on the same date to the Scheme's bank account, leading to a gap / delay in |
| 4 | SID 2026-11-25 | Redemption | 0.0413 | 0.786 | HDFC ELSS - Tax Saver Fund / Redemption / The redemption or repurchase proceeds shall be dispatched to the unitholders w |

## Fixes made during this phase
- Keyword expansion with each topic's document wording (HDFC's ELSS KIM says "until completion of three years", never "lock-in").
- "Minimum SIP" initially returned a SIP top-up rule; heading and KIM bonuses now rank the KIM's Minimum Application Amount first.
- Threshold raised from 0.45 to 0.60 after measuring off-topic scores.