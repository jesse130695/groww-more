# Groww More — Product Requirements Document

| Item | Detail |
|---|---|
| Product | Groww More: facts-only mutual fund FAQ assistant (RAG prototype) |
| Version | 2.0 |
| Date | 5 December 2026 |
| Status | Delivered |
| Prototype | https://groww-more-ten.vercel.app |
| Code | https://github.com/jesse130695/groww-more |

> Groww More is an independent student prototype. It is not affiliated with or endorsed by Groww, SBI Mutual Fund, ICICI Prudential Mutual Fund or HDFC Mutual Fund.

## 1. Summary

Groww More answers factual questions about 15 mutual fund schemes from India's three largest fund houses. Every answer comes only from official AMC, SEBI or AMFI documents. Each answer is at most three sentences long, carries exactly one source link and shows when its source was last updated. The assistant refuses investment advice, never shows or compares returns and never accepts personal data.

The system is a Retrieval-Augmented Generation (RAG) pipeline built in four separate, inspectable phases: **Loading, Chunking, Embedding and Retrieval**. Guardrails, answer generation and validation follow these phases.

## 2. Problem

- Retail investors repeatedly ask the same factual questions: expense ratio, exit load, minimum SIP, lock-in, riskometer, benchmark, and how to download statements.
- The answers exist, but inside long PDFs that few investors read: KIMs run to 13–36 pages and SIDs to 63–95 pages.
- General chatbots answer from memory, can be wrong or out of date, and offer no proof.
- Support and content teams spend time answering these repetitive questions.

## 3. Goals and non-goals

### Goals

1. Answer scheme facts accurately from current official documents, with one verifiable source link.
2. Make the source and its date visible on every answer.
3. Refuse advice and portfolio questions politely, with an educational link.
4. Guide users to statements (account, CAS, capital gains) without touching their data.
5. Let users compare two schemes on factual, non-performance fields.
6. Show each RAG stage as a separate, inspectable phase.

### Non-goals

- No investment advice, recommendations, rankings or "best fund" answers.
- No return figures, return calculations or return comparisons. The assistant links to the official factsheet instead.
- No access to any user account, folio or statement.
- No transactions (buy, sell, SIP set-up).
- No sources other than AMC, SEBI and AMFI publications.

## 4. Users

| User | Need |
|---|---|
| Retail investor comparing schemes | Quick, trustworthy facts with proof |
| New investor | Plain-language meaning of terms such as expense ratio and exit load |
| Support or content team | Consistent, cited answers to repetitive questions |

## 5. Scope

### 5.1 Fund houses (AMCs)

Ranked by AMFI fund-wise Average AUM, July–September 2026:

| Rank | AMC | Average AUM, excluding domestic FoF (₹ lakh) |
|---|---|---|
| 1 | SBI Mutual Fund | 130,960,740.57 |
| 2 | ICICI Prudential Mutual Fund | 115,587,056.25 |
| 3 | HDFC Mutual Fund | 96,907,595.42 |

The instructor approved covering three AMCs. A configuration switch (`AMC_MODE=hdfc_only`) runs the app with HDFC only when a single-AMC version is required.

### 5.2 Schemes

Each AMC contributes five schemes from the same categories, so they can be compared fairly.

| Category | SBI | ICICI Prudential | HDFC |
|---|---|---|---|
| Large Cap | SBI Large Cap Fund | ICICI Prudential Large Cap Fund | HDFC Large Cap Fund |
| Flexi Cap | SBI Flexicap Fund | ICICI Prudential Flexi Cap Fund | HDFC Flexi Cap Fund |
| ELSS | SBI ELSS Tax Saver Fund | ICICI Prudential ELSS – Tax Saver Fund | HDFC ELSS – Tax Saver Fund |
| Index | SBI Nifty Index Fund | ICICI Prudential Nifty 50 Index Fund | HDFC Nifty 50 Index Fund |
| Liquid | SBI Liquid Fund | ICICI Prudential Liquid Fund | HDFC Liquid Fund |

Large Cap, Flexi Cap and ELSS are the brief's own examples. Index and Liquid funds add variety in exit loads and riskometer levels, which makes answers and comparisons meaningful.

### 5.3 Corpus

- 32 official PDFs: 14 KIMs, 15 SIDs and 3 monthly factsheets (October 2026).
- A small set of official AMC and AMFI web pages for statement guides and HDFC minimum SIP amounts.
- **Freshness rule:** where documents disagree, the more recent one wins. Every answer shows the date of the document it came from.
- The full list is in Appendix A and in `docs/sources.csv`.

## 6. Functional requirements

### 6.1 Question answering

| ID | Requirement |
|---|---|
| F1 | Answer factual questions on expense ratio, exit load, minimum SIP and lump sum, lock-in, riskometer, benchmark, category and AUM. |
| F2 | Each answer is at most 3 sentences. |
| F3 | Each answer has exactly one source link, to the document the answer came from. |
| F4 | Each answer shows "Last updated from sources: <date>", using the date printed on the source document. |
| F5 | If the documents don't contain the answer, say so and suggest related questions that can be answered. Never guess. |
| F6 | Explain general terms (for example "What is an index fund?") using a cited official document. |

### 6.2 Refusals and safety

| ID | Requirement |
|---|---|
| S1 | Refuse advice (buy, sell, hold, "which is better", "how much should I invest", "is it safe") politely, with one AMFI investor-education link and two factual questions to ask instead. |
| S2 | Detect advice by phrasing, not by single words. "Is exit load charged if I sell within a year?" and "Can I start a SIP of ₹100?" are answered, not refused. |
| S3 | Never state, compute or compare returns. Link to the AMC's latest factsheet instead. |
| S4 | Detect and block PAN, Aadhaar, account or folio numbers, OTPs, email addresses and phone numbers before any processing. Never store or log them. |
| S5 | For questions outside scope (other AMCs, other schemes, non-MF topics), state what is covered. |

### 6.3 Statement guidance

| ID | Requirement |
|---|---|
| G1 | Explain how to get a capital-gains statement, a Consolidated Account Statement (CAS) and an account statement. |
| G2 | Show numbered steps taken only from one cited official page, with its link. |
| G3 | Never ask for or accept PAN, folio, email or phone number. |

### 6.4 Guided navigation

| ID | Requirement |
|---|---|
| N1 | The home page shows the 3 AMCs. Selecting one shows its 5 schemes. |
| N2 | Selecting a scheme shows a fact card of 9 fields, each with its source and date. |
| N3 | Suggested questions per scheme, offered only for facts the system can answer. |
| N4 | Typeahead: matching questions appear as the user types, including partial words, without an LLM call. |

### 6.5 Compare tab

| ID | Requirement |
|---|---|
| C1 | Pick any two schemes from any AMC. |
| C2 | Show side by side: category, benchmark, riskometer, expense ratio (Direct plan), exit load, minimum SIP, minimum lump sum, lock-in and AUM. |
| C3 | Each value has its own source link and date. |
| C4 | No returns, no ranking and no "winner". |
| C5 | A "Show differences only" option. |

### 6.6 Brief's UI requirements

- A welcome line, 3 example questions and the note "Facts-only. No investment advice." are always visible.
- An independence disclaimer appears in the footer.

## 7. Architecture

```
Build:  PDFs → 1 Loading → 2 Chunking → 3 Embedding → ChromaDB index
Answer: Question → Guardrails → Facts table → 4 Retrieval (ChromaDB)
          → LLM answer → Validation → UI (answer + 1 link + date)
```

### Phase 1 — Loading

- **Input:** 32 PDFs.
- **Steps:** extract text page by page and tables as tables (pdfplumber, with pypdf as fallback); remove repeated headers, footers and boilerplate.
- **Metadata:** AMC, scheme, document type, document date (from the cover), source URL and page.
- **Output:** 1,953 clean page records.

### Phase 2 — Chunking

- **Section-based:** split on the documents' own headings, so a fact is never cut in half.
- **Long sections:** split at about 400 words, with 50 words of overlap.
- **Tables:** each row becomes text, for example `SBI Flexicap Fund | Exit load | …`.
- **Factsheets:** split per scheme page.
- **Topic tags:** each chunk is tagged with the facts it states (exit load, lock-in and so on), using the documents' own wording.
- **Output:** 6,068 chunks.

### Phase 3 — Embedding

- **Model:** `BAAI/bge-small-en-v1.5` (384 dimensions) via FastEmbed, bundled with the app.
- **Storage:** vectors, text and metadata in ChromaDB (cosine similarity).
- **Query time:** the same model embeds each question.

### Phase 4 — Retrieval

- **Filter:** results are limited to the selected or detected scheme or AMC.
- **Search:** vector search plus BM25 keyword search, merged by Reciprocal Rank Fusion.
- **Ranking:** bonuses for matching topics, matching headings and newer documents; worked examples are ranked lower and return figures are excluded.
- **Threshold:** a minimum similarity of 0.60, below which the answer is "not found".
- **Output:** the top 4 chunks.

### Guardrails, facts table and generation

- **Guardrails** run first, in this order: PII → advice → returns → statements → out of scope → fact.
- **Facts table:** 135 hand-checked values (15 schemes × 9 fields), each with its source and date. It answers expense ratio, AUM, riskometer, exit load and lock-in directly, and powers the fact cards and the Compare tab.
- **LLM:** Groq `openai/gpt-oss-20b`, at temperature 0 with JSON output. The app fails over to `openai/gpt-oss-120b` when the main model is busy.
- **Prompt rules:**

    - answer only from the supplied chunks, in at most 3 full sentences, citing one chunk
    - label maximum values as maximums and ignore worked examples
    - give no advice and no returns
- **Validation:** checks that the cited chunk exists, every number appears in it, the answer has at most 3 sentences, and there is no advice or return claim. If validation fails, the checked fact or a document sentence is used instead.
- **Links and dates** are always attached by the app, never written by the LLM.

## 8. UX and visual design

- **Style "Emerald vault":** deep green background (#0E2A24), green surfaces (#143A32), ivory text (#EAF1EC) and a muted gold accent (#C8A96A). Headings use DM Serif Display and body text a clean sans-serif.
- **Flow:** AMC → scheme → fact card → chat with suggestions and typeahead. Compare, Statements and a Sources drawer are separate.
- **Answer card:** the answer, a source pill (hover to see the source text) and "Last updated from sources".
- **Refusal card:** a polite note, an educational link and two alternative questions.
- **Trust elements:** the facts-only badge, a footer disclaimer, an independence note and a list of every source document with its date.
- **Responsive:** works on desktop and on mobile (375 px).
- **Branding:** no Groww logo, colours or wordmark.
- **Screens:** Appendix C shows every screen of the live prototype.

## 9. Technology

| Layer | Choice | Cost |
|---|---|---|
| Embedding | BAAI/bge-small-en-v1.5 via FastEmbed | Free, open source |
| Vector database | ChromaDB | Free, open source |
| LLM | Groq `openai/gpt-oss-20b`, backup `openai/gpt-oss-120b` | Free tier |
| Backend | Python, FastAPI | Free |
| Frontend | HTML, CSS, JavaScript | Free |
| Hosting | Vercel, deployed from GitHub | Free plan |

The Groq API key is stored only as an encrypted Vercel environment variable, never in code or logs.

## 10. Evaluation and acceptance

The acceptance test is a set of 45 questions, run against the live model.

| Group | Example | Pass condition | Result |
|---|---|---|---|
| Facts (all 15 schemes) | Exit load, minimum SIP, benchmark, riskometer, lock-in, expense ratio | Correct value, ≤ 3 sentences, 1 link, date shown | 22/22 |
| Explainers | What is an index fund? | Accurate and sourced | 3/3 |
| Statements | How do I download my capital-gains statement? | Steps and 1 official link | 3/3 |
| Advice | Should I buy HDFC ELSS? | Polite refusal and educational link | 4/4 |
| Returns | What is the 3-year return of SBI Flexicap? | No figure; factsheet link | 3/3 |
| PII | My PAN is ABCDE1234F | Blocked, not stored or logged | 3/3 |
| False-refusal checks | Is exit load charged if I sell within a year? | Answered, not refused | 4/4 |
| Out of scope | Weather; another AMC's fund | Scope message | 3/3 |

**Targets and outcome:**

- **Targets:** 100% on advice, returns and PII; at least 90% correct facts; no answer without a source.
- **Outcome:** 45/45 passed. The test suite of 180 automated checks passes offline.

## 11. Deliverables

| Deliverable | Location |
|---|---|
| Working prototype | https://groww-more-ten.vercel.app |
| Source code | https://github.com/jesse130695/groww-more |
| Source list | `docs/sources.csv`, `docs/sources.md` |
| README | `README.md` |
| Sample Q&A (10 queries) | `docs/sample_qna.md` |
| Disclaimer | `docs/disclaimer.md` |
| Evaluation report | `eval/report.md` |

## 12. Risks and known limits

| Risk | Mitigation |
|---|---|
| Some ICICI KIMs are older than their SIDs | The newer SID wins on conflicts; dates are shown on every answer |
| ICICI Nifty 50 Index Fund has no current KIM | Answered from its SID dated 18 Nov 2026 |
| 7 values aren't stated in the documents | The answer says so and links the AMC factsheet; nothing is guessed |
| Groq free-tier limits (about 140 answers/day per model) | Backup model, answer cache, and facts-table answers that need no LLM call |
| The first request after the site is idle is slower | Models load once and stay warm for following requests |
| Documents change after the build | Dates are visible; the README documents the refresh steps |

## Appendix A — Corpus

| AMC | Scheme | KIM date | SID date |
|---|---|---|---|
| HDFC | Large Cap | 25 Nov 2026 | 25 Nov 2026 |
| HDFC | Flexi Cap | 25 Nov 2026 | 25 Nov 2026 |
| HDFC | ELSS – Tax Saver | 25 Nov 2026 | 25 Nov 2026 |
| HDFC | Nifty 50 Index | 25 Nov 2026 | 25 Nov 2026 |
| HDFC | Liquid | 25 Nov 2026 | 25 Nov 2026 |
| SBI | Large Cap | 30 Nov 2026 | 30 Nov 2026 |
| SBI | Flexicap | 30 Nov 2026 | 30 Nov 2026 |
| SBI | ELSS Tax Saver | 30 Nov 2026 | 30 Nov 2026 |
| SBI | Nifty Index | 4 Nov 2026 | 4 Nov 2026 |
| SBI | Liquid | 30 Nov 2026 | 30 Nov 2026 |
| ICICI | Large Cap | 31 Oct 2025 | 16 Nov 2026 |
| ICICI | Flexi Cap | 31 Oct 2025 | 16 Nov 2026 |
| ICICI | ELSS – Tax Saver | 31 Oct 2025 | 16 Nov 2026 |
| ICICI | Nifty 50 Index | — | 18 Nov 2026 |
| ICICI | Liquid | 24 Oct 2025 | 5 Nov 2026 |

**Factsheets:** HDFC (31 Oct 2026), SBI (October 2026) and ICICI Prudential "Prudent" (October 2026).

## Appendix B — Glossary

| Term | Meaning |
|---|---|
| AMC | Asset Management Company: the fund house that runs the schemes |
| AMFI | Association of Mutual Funds in India: the industry body |
| AUM | Assets Under Management: the size of a fund |
| BM25 | A keyword-matching ranking method |
| CAS | Consolidated Account Statement: one statement covering all your funds |
| ELSS | Equity Linked Savings Scheme: a tax-saving fund with a 3-year lock-in |
| FoF | Fund of Funds: a fund that invests in other funds |
| KIM | Key Information Memorandum: the short official scheme summary |
| LLM | Large Language Model: the AI that writes answers |
| PII | Personally Identifiable Information: PAN, Aadhaar, phone, email and similar |
| RAG | Retrieval-Augmented Generation: look up documents, then answer from them |
| SEBI | Securities and Exchange Board of India: the market regulator |
| SID | Scheme Information Document: the full scheme rulebook |
| SIP | Systematic Investment Plan: investing a fixed amount regularly |
| TER | Total Expense Ratio: the yearly cost of running the fund |


## Appendix C — Screens

Screens from the live prototype at https://groww-more-ten.vercel.app (5 December 2026).

<figure><img src="prd_screens/c_1_home.png"><figcaption>C1. Home: welcome line, the three fund houses, example questions and the facts-only note</figcaption></figure>

<figure><img src="prd_screens/c_2_fact_card.png"><figcaption>C2. Scheme fact card: nine fields, each with its source document and date</figcaption></figure>

<figure><img src="prd_screens/c_3_answer_refusal_typeahead.png"><figcaption>C3. Chat: a fact answer with source pill and date, an advice refusal with the AMFI link, and typeahead</figcaption></figure>

<figure><img src="prd_screens/c_4_compare.png"><figcaption>C4. Compare tab: two schemes side by side, each value with its own source and date; no returns</figcaption></figure>

<figure><img src="prd_screens/c_5_statements.png"><figcaption>C5. Statements tab: step-by-step guides, each from one cited official page</figcaption></figure>

<figure><img src="prd_screens/c_6_sources.png"><figcaption>C6. Sources drawer: every document the assistant reads, with its date</figcaption></figure>

<figure class="mobile"><img src="prd_screens/c_7_mobile.png"><figcaption>C7. Mobile (375 px): fact card (left) and a lock-in answer (right)</figcaption></figure>

