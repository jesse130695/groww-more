# Phase 6 — Generation and validation report

**LLM:** Groq `openai/gpt-oss-20b` (backup `openai/gpt-oss-120b`), temperature 0, JSON output `{answer, chunk}`, ≤200 tokens, retry on rate limit (1 s, 3 s). The model only picks words and the chunk it used; **the app attaches the link and date** from that chunk, so links cannot be invented.

**Validation:** answer must cite a real chunk · ≤ 3 sentences (trimmed) · every number must appear in the cited chunk · no advice or return wording (benchmark names like "Total Returns Index" allowed). Any failure → extractive template answer from the document text. No LLM key or Groq unreachable → template answer.

**Tests:** 14/14 (140/140 overall). The trace below uses a simulated LLM output so it is reproducible; live Groq results are at the end.

## End-to-end trace: "Can I redeem HDFC ELSS before 3 years?"

1. **Guardrail:** `fact`
2. **Retrieval:** scope = HDFC ELSS - Tax Saver Fund, topics = ['lock_in'], best similarity 0.786
3. **Chunks sent to the LLM:**

| ID | Doc | Section | Score |
|---|---|---|---|
| C1 | KIM 2026-11-25 | Scheme Specific Risk Factors | 0.0561 |
| C2 | SID 2026-11-25 | Minimum amount for purchase/redemption/sw itc | 0.0477 |
| C3 | SID 2026-11-25 | 3. Operational issues; or | 0.0464 |
| C4 | SID 2026-11-25 | Redemption | 0.0413 |

4. **Prompt (system part, abridged):**
```
You are Groww More, a facts-only assistant for mutual fund scheme documents.

Rules:
1. Answer ONLY from the CONTEXT chunks. Never use outside knowledge.
2. At most 3 short sentences. Plain language. State the fact directly.
3. Copy numbers, percentages, amounts and periods exactly as written in the chunk.
4. No advice, opinions, recommendations, predictions or comparisons of quality.
5. Never state, calculate or compare returns or performance.
6. If the CONTEXT does not contain the answer, set "answer" to "NOT_FOU …
```
5. **LLM raw output (simulated):** `{"answer": "No. Units of HDFC ELSS - Tax Saver Fund cannot be redeemed or switched out until three years from the date of allotment.", "chunk": "C1"}`
6. **Validation:** {'ok': True, 'reasons': []}
7. **Response shown to the user:**
```json
{
  "type": "fact",
  "answer": "No. Units of HDFC ELSS - Tax Saver Fund cannot be redeemed or switched out until three years from the date of allotment.",
  "source_title": "Key Information Memorandum \u2014 HDFC ELSS - Tax Saver Fund",
  "source_url": "https://files.hdfcfund.com/s3fs-public/KIM/2026-11/KIM_HDFC%20ELSS%20-%20Tax%20Saver%20Fund%20dated%20November%2025%2C%202026.pdf?VersionId=jusR0.yTxErEAffHZFY1oWzaCjI.yq8x",
  "last_updated": "25 Nov 2026"
}
```

## Validation catching a bad answer

Simulated LLM output: `{"answer": "No, the lock-in is 5 years.", "chunk": "C1"}` ("5 years" is not in the document)

- Validation: {'ok': False, 'reasons': ["numbers not in source: ['5']"]}
- Method used instead: **template**
- Answer shown: "Scheme Specific Risk Factors: Units of the Scheme cannot be assigned/transferred/pledged/redeemed/switched out until completion of three years from the date of allotment of the respective Units."

## Other response types
| Question | Type | Link |
|---|---|---|
| Should I buy HDFC ELSS? | refusal | AMFI — Risks in Mutual Funds (investor education) |
| What is the 3-year return of SBI Flexicap Fund? | returns | SBI Mutual Fund factsheet |
| My PAN is ABCDE1234F | pii | — |
| How do I download my capital gains statement? | statements | AMFI — Download Consolidated Account Statement (CAS) |
| What's the weather? | out_of_scope | — |

## Known limitation
Template answers (used only when the LLM is unavailable or its answer fails validation) quote the document directly and can be clumsy, e.g. long exit-load tables. Phase 7's hand-checked facts table makes them precise.

## Live Groq test (5 Dec 2026, ~02:45 IST)

**Model change:** the Groq key's account has no access to `llama-3.1-8b-instant` (404 "model does not exist or you do not have access"). Models available to it include `openai/gpt-oss-20b` and `openai/gpt-oss-120b` (production). Main model is now `openai/gpt-oss-20b`; `openai/gpt-oss-120b` is the automatic backup when the main model hits its free per-minute limit.

| Scheme | Question | Live answer (abridged) | Method |
|---|---|---|---|
| SBI Liquid Fund | Exit load? | Day 1 0.0070%, Day 2 0.0065% … Day 7 onwards NIL | LLM |
| ICICI Nifty 50 Index | Benchmark? | Nifty 50 TRI | LLM |
| HDFC Flexi Cap | Minimum SIP? | ₹100/- and any amount thereafter | LLM |
| HDFC Flexi Cap | Exit load if I sell within a year? | 1.00% within 1 year of allotment; nil after 1 year | LLM |
| SBI ELSS Tax Saver | Lock-in? | 3 years from the date of allotment | LLM |
| SBI Large Cap | Fund manager? | Mr. Saurabh Pant | LLM |
| ICICI Large Cap | Expense ratio? | Maximum base expense ratio permissible: up to 2.10% (labelled as a maximum) | LLM |
| HDFC Liquid | Riskometer? | Not found (level is shown only as an image in the PDF) → Phase 7 facts table | — |

**Prompt fixes from the live test:** answers must be complete sentences naming the scheme, include conditions (e.g. the full exit-load schedule), and say when a figure is a **maximum** (SIDs state the maximum TER allowed, not the actual TER). Speed: 0.3–1.0 s per answer.


## Re-run with `openai/gpt-oss-20b` (all 15 schemes, 02:45–03:00 IST)

**Sweep:** exit load and benchmark for all 15 schemes = 30 live questions → **28 answered by the LLM, 2 by the template**, all with a source and date.

**Bug found and fixed — worked examples:** for ICICI Prudential ELSS – Tax Saver Fund the bot answered "1.00% exit load within 12 months". The SID's real term is **"EXIT LOAD: NIL"**; the 1.00% comes from a worked example in the same SID ("Say, in the above illustration the exit load applicable is…"). Validation passed it because the numbers really are in that chunk. Fixes:
- Retrieval ranks chunks with illustrations/examples lower (`ILLUSTRATION_PENALTY`).
- Prompt rule 5: ignore illustrations, examples and hypothetical cases; prefer the chunk that states the scheme's own term.
- Template fallback skips example sentences and prefers sentences that state a figure (%, ₹, Nil, days/months/years); long exit-load schedules (up to 650 characters) are allowed.
- New test: the top chunk for ICICI ELSS exit load is not the illustration, and "Nil" is in the top 3.
After the fix the bot answers "**NIL**" for ICICI ELSS.

**Checked against the documents so far:** HDFC Large Cap, Flexi Cap, ELSS, Nifty 50 Index and Liquid (exit load and benchmark) and ICICI ELSS (exit load). The remaining schemes are checked value by value in Phase 7's facts table.

**Known rough edges:** HDFC Liquid's exit-load answer contains a garbled table header ("within \"X\" days"), though all figures are correct; template answers quote the document and can be long.

| Scheme | Exit load (live) | Benchmark (live) |
|---|---|---|
| HDFC Large Cap Fund | HDFC Large Cap Fund: An Exit Load of 1.00% is payable if Units are redeemed or switched‑out within 1 year from | The benchmark is the NIFTY 100 Total Returns Index (TRI). |
| HDFC Flexi Cap Fund | HDFC Flexi Cap Fund charges an Exit Load of 1.00% on each purchase or switch‑in of units if the units are rede | HDFC Flexi Cap Fund is benchmarked to the NIFTY 500 Index (TRI). |
| HDFC ELSS - Tax Saver Fund | HDFC ELSS - Tax Saver Fund: Exit Load is Nil. | The benchmark for the HDFC ELSS – Tax Saver Fund is the Nifty 500 Index (TRI). |
| HDFC Nifty 50 Index Fund | Load Structure Exit Load: - − In respect of each purchase / switch-in of Units, an Exit Load of 0.25% is payab | The benchmark for the HDFC Nifty 50 Index Fund is the Nifty 50 Index (TRI). |
| HDFC Liquid Fund | HDFC Liquid Fund – Exit Load: Units redeemed or switched incur an exit load as a % of the out within "X" days  | The benchmark for the HDFC Liquid Fund is the CRISIL Liquid Debt A-I Index (as per AMFI Ti |
| SBI Large Cap Fund | SBI Large Cap Fund – Continuous Offer exit load: 0.25% for exit within 30 days from the date of allotment, 0.1 | SBI Large Cap Fund – The benchmark is BSE 100 TRI (Total Return Index). |
| SBI Flexicap Fund | SBI Flexicap Fund – Exit Load: For exit on or before 30 days from the date of allotment 0.10%; for exit after  | The scheme is benchmarked against the BSE 500 Index TRI. |
| SBI ELSS Tax Saver Fund | The exit load is Nil. | The benchmark for the SBI ELSS Tax Saver Fund is the BSE 500 TRI Index. |
| SBI Nifty Index Fund | SBI Nifty Index Fund – Exit Load: For exit within 15 days from the date of allotment – 0.20%; for exit on or a | The benchmark for the SBI Nifty Index Fund is the Nifty 50 Index TRI. |
| SBI Liquid Fund | SBI Liquid Fund has an exit load of 0.0070% on Day 1, 0.0065% on Day 2, 0.0060% on Day 3, 0.0055% on Day 4, 0. | The benchmark for the SBI Liquid Fund is NIFTY Liquid Index A-I. |
| ICICI Prudential Large Cap Fund | ICICI Prudential Large Cap Fund – Exit Load: 1% of the applicable NAV if the amount sought to be redeemed or s | The benchmark for the ICICI Prudential Large Cap Fund is NIFTY 100 TRI. |
| ICICI Prudential Flexi Cap Fund | ICICI Prudential Flexi Cap Fund has an exit load of 1% of the applicable NAV if the amount is redeemed or swit | The benchmark for the ICICI Prudential Flexi Cap Fund is the BSE 500 TRI. |
| ICICI Prudential ELSS - Tax Saver Fund | NIL (after fix) | The benchmark for the ICICI Prudential ELSS – Tax Saver Fund is the Nifty 500 TRI (Total R |
| ICICI Prudential Nifty 50 Index Fund | Exit Load Nil (No Entry Load shall be charged) Any redemption/switch arising out of excess holding by an inves | The benchmark of the ICICI Prudential Nifty 50 Index Fund is Nifty 50 TRI. |
| ICICI Prudential Liquid Fund | ICICI Prudential Liquid Fund – Exit Load is levied on investors within 7 days of their investment on a graded  | The benchmark of the ICICI Prudential Liquid Fund is CRISIL Liquid Debt A-I Index. |

Tests: **141/141** pass.

## Audit of Phases 0–6 after the model change (03:00–03:20 IST)

| Phase | Depends on the LLM? | Finding | Action |
|---|---|---|---|
| 0 Setup | No (model name in settings only) | Correct | `LLM_MODEL = openai/gpt-oss-20b`, `LLM_BACKUP_MODEL = openai/gpt-oss-120b` |
| 1–3 Loading, Chunking, Embedding | No | Unaffected; artefacts unchanged (1,953 pages, 6,068 chunks, 6,068 vectors) | No rebuild needed |
| 4 Retrieval | No | Unaffected | — |
| 5 Guardrails | No | Not model-related: "What are the plans and options?" was wrongly out of scope (plurals missing) | Plurals added; with a scheme selected, retrieval decides "not found" |
| 6 Generation | **Yes** | `max_tokens` 700 was oversized (real use 56–109) | Lowered to 400 |
| 6 Generation | **Yes** | Rate limit after ~5 rapid questions: waits of 1 s + 3 s on the busy model before the backup → ~5 s answers and template fallbacks | Instant failover main → backup; wait only if both busy. 10-question burst: **21.7 s → 6.5 s**, slowest answer 4.9 s → 1.5 s |
| 6 Generation | **Yes** | Repeated demo questions spend the per-minute limit | Cache for LLM answers (repeat = 0 s) |
| 6 Generation | **Yes** | Riskometer question answered with a general definition | Prompt rule 6: a definition is not the scheme's value → NOT_FOUND (levels come from Phase 7's facts table) |
| 6 Validation | **Yes** | Correct index-fund objective ("track the returns of the Nifty 50") rejected as "return wording" | Only return **claims** (return word next to a figure, or CAGR/XIRR) are blocked |
| Tests | **Yes** | Since the key was added, the test suite called Groq for real (3 s → 15 s, uses the free limit) | `tests/conftest.py`: tests run offline; live checks run on purpose |
| Docs | — | PRD, Architecture and Implementation Plan named `llama-3.1-8b-instant` | Updated; PRD PDF rebuilt (v1.1) |

**Measured on gpt-oss-20b:** 1,046–1,638 prompt tokens + 56–109 completion tokens per answer; 0.3–1.5 s per answer.
**Tests:** 147/147 pass, offline, ~3 s.
