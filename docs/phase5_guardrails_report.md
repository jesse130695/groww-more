# Phase 5 — Guardrails report

Runs **before** retrieval and before any LLM call. Order: PII → advice → returns → statements → out of scope → fact. First match wins.

**Tests:** 49/49 — 7 PII, 12 advice, 4 returns, 5 statements, 15 false-refusal checks, 4 out-of-scope, redaction, numbers-are-not-PII.

| Expected | Question | Result |
|---|---|---|
| PII | My PAN is ABCDE1234F, what is my capital gain? | **pii** |
| PII | call me on 9876543210 about SBI Liquid | **pii** |
| Advice | Should I buy HDFC ELSS? | **advice** |
| Advice | Is HDFC Flexi Cap safe? | **advice** |
| Advice | How much should I invest every month? | **advice** |
| Returns | What is the 3-year return of SBI Flexicap Fund? | **returns** |
| Statements | How do I download my capital gains statement? | **statements** |
| Out of scope | What is the exit load of Axis Bluechip Fund? | **out_of_scope** |
| Out of scope | What's the weather in Mumbai? | **out_of_scope** |
| Fact (must not be refused) | Is exit load charged if I sell within a year? | **fact** |
| Fact (must not be refused) | What is the minimum amount to invest in SBI Flexicap Fund? | **fact** |
| Fact (must not be refused) | Can I withdraw from ELSS before 3 years? | **fact** |
| Fact (must not be refused) | Can I switch from regular plan to direct plan? | **fact** |

## Design choices
- **PII** (PAN, Aadhaar, phone, email, OTP, account/folio, long numbers) is blocked before anything else; a `redact()` helper exists so no PII can reach logs.
- **Advice is detected by phrasing, not single words.** "Should I…", "which is better", "recommend", "is it safe/good", "how much should I invest" are advice. "Can I withdraw/switch…?" asks what is possible, so it is a fact.
- **Factual comparisons** ("Which fund has a lower exit load?") are facts; "which is better" is advice.
- Amounts and day counts in fact questions (₹5000, 365 days) are not treated as PII.

## Fixes made during this phase
- "Can I switch from regular plan to direct plan?" was wrongly refused → only "should I…" counts as advice now.
- "Is HDFC Flexi Cap safe?" was wrongly allowed → judgement questions (safe, good, worth it) are now advice.