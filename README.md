# Enterprise Knowledge Assistant

A retrieval-augmented generation (RAG) system that answers questions about a collection of PDF documents, cites the source file and page for every answer, and says so when the documents don't contain the answer.

![Screenshot of the app](docs/screenshot.png)

I built it as an end-to-end project: PDF ingestion, hybrid retrieval with reranking, grounded answer generation, a FastAPI backend, a Streamlit UI, and a hand-graded evaluation on 46 questions. Several ideas I tried did not help, and I kept those results in the repo.

## What it answers questions about

Five public documents (not included in this repo; download links are below):

- NIST Cybersecurity Framework 2.0 (NIST CSWP 29)
- NIST CSF 2.0 Resource & Overview Guide (NIST SP 1299)
- NIST AI Risk Management Framework 1.0 (NIST AI 100-1)
- NIST Generative AI Profile (NIST AI 600-1)
- ACME Corporation Employee Policy Handbook (a fictional sample document)

## How it works

```mermaid
flowchart LR
  A[PDFs] --> B[Extract text and page numbers]
  B --> C[Chunk: 160 words, 40 overlap]
  C --> D[Embeddings: bge-small]
  D --> E[(FAISS index)]
  C --> F[BM25 keyword index]
  Q[Question] --> G[Hybrid retrieval: top 30]
  E --> G
  F --> G
  G --> H[Cross-encoder rerank: top 5]
  H --> I[LLM answer from passages only]
  I --> J[Answer with citations, or a refusal]
```

1. **Extract:** PyMuPDF reads each page, keeping the file name and page number. Ligatures and line-break hyphens are cleaned.
2. **Chunk:** each page is split into 160-word chunks with 40 words of overlap (461 chunks in total).
3. **Embed and index:** `BAAI/bge-small-en-v1.5` embeddings stored in FAISS, plus a BM25 keyword index.
4. **Retrieve:** the dense and keyword rankings are merged with reciprocal rank fusion to get 30 candidates.
5. **Rerank:** a cross-encoder (`ms-marco-MiniLM-L-6-v2`) reorders the candidates and the top 5 go to the model.
6. **Generate:** Gemini answers using only those passages, cites them as [1], [2], and replies "I couldn't find this in the provided documents." when the answer isn't there.
7. **Serve:** a FastAPI backend (`/ask`, `/health`) and a Streamlit UI.

## Results

I wrote 46 test questions from the documents: 34 single-document and 4 multi-document questions the documents answer, plus 8 questions they cannot answer. Each answerable question has a reference answer and the page(s) where the answer lives. Questions 1-18 were used while choosing the chunk size and reranker; questions 19-46 were not.

### Answer quality (hand-graded)

| Measure | Result |
|---|---|
| Answerable questions answered | 32 of 38 |
| Correct when it answers | 28 of 32 (88%) |
| At least partly correct | 32 of 32 |
| End to end, all 38 answerable questions | 74% correct, 84% at least partly correct |
| Unanswerable questions correctly refused | 8 of 8 |
| Wrongly refused answerable questions | 6 of 38 |

"Partial" means the answer was accurate and sourced but missed a key point of the reference answer. I graded the answers myself against reference answers I wrote, so treat the numbers as indicative.

### Retrieval (is the labelled page in the top results?)

All 38 answerable questions, 160-word chunks unless noted:

| Setup | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| Embeddings only | 37% | 63% | 68% | 0.50 |
| + reranking | 47% | 74% | 74% | 0.59 |
| + reranking + cleaned text | 50% | 68% | 74% | 0.60 |
| Hybrid search only | 42% | 66% | 68% | 0.53 |
| **Hybrid + reranking (final)** | **53%** | **68%** | **76%** | **0.62** |
| Final, with 80-word overlap | 58% | 68% | 71% | 0.64 |
| Final, with heading-aware chunks | 50% | 66% | 71% | 0.58 |

For single-document questions the final setup finds the labelled page in the top 5 for 85% of questions. On the first 18 questions, 80-word chunks reached 56% hit@5, 120-word chunks 67%, 160-word chunks 72% and 250-word chunks 61%, which is why I chose 160.

One question moves these numbers by about 2.6 points, so differences of one or two questions are noise.

## What didn't work

- **Cleaning ligatures and hyphenation** in the extracted text made no measurable difference.
- **Heading-aware chunking** (one chunk per numbered section) was slightly worse than fixed-size chunks.
- **More chunk overlap** traded a better first result for a worse top 5, which I read as noise.
- **Hybrid search** gave only a one-question gain over reranking alone.

## Known limitations

- Five of the six wrongly refused questions are about short, list-style pages (the risk list in the Generative AI Profile and one AI RMF page). The answer is a single entry in a block of definitions, and fixed-size chunks split or bury it. I diagnosed the ranks of those chunks, tried three fixes, and none helped.
- Retrieval found both pages for none of the 4 multi-document questions, although the model answered three of them partly from other passages.
- One answer (Q7) was fluent and cited but missed the recommendation the question asked about. This kind of answer is harder to catch than a refusal.
- My refusal check looks only at whether an answer starts with the refusal sentence, so one answer that ended with it was counted as answered.
- The test set is small, was written by me, and was partly used for tuning.
- The free Gemini tier has small rate limits and occasional overload errors.

## Run it yourself

Python 3.12 is recommended.

```bash
git clone https://github.com/YOUR-USERNAME/enterprise-knowledge-assistant.git
cd enterprise-knowledge-assistant
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Download the documents into `data/`:

```bash
mkdir -p data
curl -L -o data/nist_csf_2_0.pdf https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf
curl -L -o data/nist_csf_overview_guide.pdf https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1299.pdf
curl -L -o data/nist_ai_rmf_1_0.pdf https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf
curl -L -o data/nist_genai_profile.pdf https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
curl -L -o data/acme_employee_handbook.pdf https://microsoft.github.io/mcs-labs/labs/mcs-orchestration/company_policies_sample.pdf
```

Create a `.env` file (never commit it). Get a free Gemini API key from Google AI Studio and use a Flash or Flash-Lite model ID that your key supports:

```
LLM_PROVIDER=gemini
LLM_MODEL=your-model-id
GEMINI_API_KEY=your-key
RERANK=1
HYBRID=1
```

Build the index, then start the app:

```bash
python -m app.index
python -m streamlit run app/ui.py
```

To run the API instead (interactive docs at http://127.0.0.1:8000/docs):

```bash
python -m uvicorn app.main:app --reload
```

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Why would an organization build current and target profiles?", "top_k": 5}'
```

### Reproduce the evaluation

```bash
HYBRID=1 RERANK=1 python -m app.evaluate    # retrieval metrics, no LLM calls
python -m app.eval_answers                  # generate answers in batches
python -m app.grade                         # grade the answers by hand
```

## Project layout

```
app/
  extract.py      PDF text extraction with page numbers
  chunk.py        chunking
  index.py        embeddings and FAISS index
  retrieve.py     hybrid search and reranking
  generate.py     grounded answer generation (Gemini, Ollama or Anthropic)
  main.py         FastAPI backend
  ui.py           Streamlit UI
  evaluate.py, eval_answers.py, grade.py   evaluation tools
eval/
  questions.json  46 test questions with reference answers
  grades.json     hand-graded results
```

## Built by

Reeya Bharati