# Groww More — facts-only mutual fund FAQ assistant

**Facts-only. No investment advice.**

Groww More answers factual questions about 15 mutual fund schemes from 3 AMCs (*Asset Management Companies: the fund houses*), using only their official documents. Every answer has at most 3 sentences, one source link and "Last updated from sources: <date>". It refuses advice with an educational link, never quotes returns (it links the factsheet instead) and never asks for or stores personal details.

> Independent student prototype. Not affiliated with or endorsed by Groww, SBI Mutual Fund, ICICI Prudential Mutual Fund or HDFC Mutual Fund.

- **Prototype:** **https://groww-more-ten.vercel.app** · [GitHub](https://github.com/jesse130695/groww-more)
- **Deliverables:** [sources.csv](docs/sources.csv) · [sources.md](docs/sources.md) · [sample Q&A](docs/sample_qna.md) · [disclaimer](docs/disclaimer.md) · [evaluation report](eval/report.md)

## Scope

| AMC | Large Cap | Flexi Cap | ELSS | Nifty 50 Index | Liquid |
|---|---|---|---|---|---|
| SBI | SBI Large Cap Fund | SBI Flexicap Fund | SBI ELSS Tax Saver Fund | SBI Nifty Index Fund | SBI Liquid Fund |
| ICICI Prudential | Large Cap Fund | Flexi Cap Fund | ELSS - Tax Saver Fund | Nifty 50 Index Fund | Liquid Fund |
| HDFC | Large Cap Fund | Flexi Cap Fund | ELSS - Tax Saver Fund | Nifty 50 Index Fund | Liquid Fund |

**Corpus:** 32 official PDFs: 14 KIMs (*Key Information Memorandum: the short scheme summary*), 15 SIDs (*Scheme Information Document: the full scheme rulebook*) and 3 October-2026 factsheets. A few official web pages are also used for statement guides and HDFC minimum SIP. The full list is in [docs/sources.md](docs/sources.md).

`AMC_MODE=hdfc_only` (in `config/settings.py` or as an environment variable) restricts the app to HDFC, the brief's one-AMC option.

## How it works: RAG (*Retrieval-Augmented Generation: look up the documents, then write the answer from them*)

| Phase | What happens | Code |
|---|---|---|
| 1. Loading | pdfplumber reads text and tables from 32 PDFs (pypdf fallback). Repeated headers and footers are removed. Result: 1,953 pages, 0 failures. | `pipeline/p1_loading.py` |
| 2. Chunking | Section-based chunks of about 400 words with 50 overlap. Each table row becomes "Scheme \| Field \| Value". Chunks get topic tags such as exit_load and lock_in. Result: 6,068 chunks. | `pipeline/p2_chunking.py` |
| 3. Embedding | `BAAI/bge-small-en-v1.5` via FastEmbed (384 dimensions) into ChromaDB (cosine). The model weights are bundled in `models/`. | `pipeline/p3_embedding.py` |
| 4. Retrieval | Scheme/AMC filter. Vector search plus BM25 (*keyword ranking*), merged by RRF (*Reciprocal Rank Fusion*). Topic, heading and newer-document bonuses; worked examples ranked lower. Similarity must be ≥ 0.60. | `app/retrieval.py` |

The four RAG phases are followed by these steps:
- **Guardrails** (`app/guardrails.py`): PII (*Personally Identifiable Information*) → advice → returns → statements → out of scope → fact.
- **Generation** (`app/generation.py`): Groq `openai/gpt-oss-20b`, temperature 0, JSON output. Fails over to `openai/gpt-oss-120b`.
- **Validation** (`app/validation.py`): checks that the cited chunk exists, the answer has ≤ 3 sentences, every number appears in the chunk, and there is no advice or return claim.
- **Facts table** (`data/facts.json`): 135 hand-checked values. Expense ratio, AUM (*Assets Under Management: fund size*), riskometer, exit load and lock-in are answered from it first.

The app attaches the link and date itself; the LLM (*Large Language Model*) never writes links.

**App:** FastAPI (`app/main.py`) plus a plain HTML/CSS/JS UI (`web/`). It has a fund house → scheme → fact card flow, chat with typeahead and suggestions, a Compare tab (facts only, no returns, no "better"), statement guides and a Sources drawer.

## Run locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
echo "GROQ_API_KEY=your_key" > .env        # free key from console.groq.com
uvicorn app.main:app --reload             # http://localhost:8000
```

Without a key the app still works: answers come from the facts table or a checked document sentence.

**Tests:** `pytest -q` runs 180 tests offline, with no Groq calls. **Evaluation:** `python -m eval.run_eval` runs 45 questions against the live model.

## Rebuild the index (when documents change)

1. Put the new PDFs in `data/raw/<amc>/` and update `config/corpus.yaml` (its `doc_date` is the date printed on the cover).
2. Run `python -m pipeline.build_all` (Loading → Chunking → Embedding; about 35 min on 2 CPUs). If embedding is interrupted, `python -m pipeline.p3_embedding --resume` continues it.
3. Re-check `data/facts.json` against the new documents (`pipeline/p7_facts.py` extracts values; review them by hand).
4. Run `pytest -q` and `python -m eval.run_eval`.

## Deploy (Vercel)

`index.py` exposes the FastAPI app; `vercel.json` excludes the raw PDFs and tests from the function. On Vercel the Chroma index is copied to `/tmp`, because the filesystem is read-only. Add `GROQ_API_KEY` under Project → Settings → Environment Variables, then redeploy. `/api/health` reports whether the index and the LLM are ready.

## Evaluation (5 Dec 2026, live model)

45/45 passed: facts 22/22, advice 4/4, returns 3/3, PII 3/3, false-refusal checks 4/4, explainers 3/3, statements 3/3, out of scope 3/3. There were 0 answers without a source. The first run scored 42/45; the fixes are listed in [eval/report.md](eval/report.md). The questions were written by us, so this measures known phrasings.

## Known limits

- Some ICICI KIMs date from October 2025; their newer SIDs take priority.
- ICICI Nifty 50 Index Fund is answered from its SID only.
- Facts are as of each document's date; see "Rebuild the index" above to refresh the corpus.
- Free-tier LLM limits may slow answers under heavy use (about 140 answers/day per model, about 280 with the backup). Repeated questions are cached.
- 7 values aren't stated in our documents: the actual expense ratio for ICICI Liquid, ICICI Nifty 50, SBI ELSS and SBI Nifty; AUM for HDFC Nifty 50, ICICI Nifty 50 and SBI Nifty. The app says so and links the factsheet.
- HDFC minimum SIP comes from HDFC's official scheme web pages (read 4 Dec 2026), because HDFC's KIMs don't state it.
