# ResearchMate

**An open-source, evidence-first assistant for reading and exploring scientific literature.**

ResearchMate provides a local research library, PDF text extraction, cross-paper question answering, page-level evidence snippets, and optional LLM synthesis through an OpenAI-compatible API.

![ResearchMate preview](https://placehold.co/1200x620/1d2941/ffffff?text=ResearchMate+%7C+Evidence-first+research+assistant)

## Features

- Upload text-based research PDFs (up to 25 MB each).
- Extract text while retaining page numbers.
- Search your paper library by title and filename.
- Ask questions across up to five selected papers.
- Inspect supporting excerpts, paper names, and page numbers.
- Optional AI-generated answers using an OpenAI-compatible Chat Completions endpoint.
- Generate a structured paper summary.
- Create named collections.
- Responsive interface with no frontend build step.

## Important scope and limitations

This is a functional development MVP, not a validated scientific literature-review system.

- Retrieval currently uses transparent lexical term matching. It does not yet use vector embeddings, semantic search, or a reranker.
- Scanned/image-only PDFs are not OCR-processed.
- Title extraction is heuristic; check bibliographic metadata manually.
- Without an API key, ResearchMate returns relevant evidence passages rather than generating a synthesized answer.
- AI answers can be wrong. Verify claims and citations against the original publication.
- This version has no authentication or multi-user authorization. Do not expose it publicly with private papers.
- Before production deployment, add authentication, access controls, rate limits, secure file storage, malware scanning, robust database migrations, and privacy controls.

## Technology

- Python 3.10+
- FastAPI + Uvicorn
- PyMuPDF
- SQLite
- Vanilla JavaScript, HTML, CSS
- HTTPX for optional AI provider calls

## Quick start

### 1. Clone

```bash
git clone https://github.com/YOUR_USERNAME/researchmate.git
cd researchmate
```

### 2. Create a virtual environment

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Optional AI configuration

ResearchMate works without an API key in evidence-retrieval mode.

Copy `.env.example` to `.env` and configure an OpenAI-compatible endpoint:

```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

Do not commit `.env` or expose credentials in browser-side code.

### 5. Run

```bash
uvicorn app:app --reload
```

Open:

- Web app: http://127.0.0.1:8000
- Interactive API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

The `data/` directory and SQLite database are created automatically. Uploaded PDFs and extracted text remain on the machine running the server.

## Repository structure

```text
researchmate/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
└── static/
    ├── index.html
    ├── styles.css
    └── app.js
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service and AI status |
| GET | `/api/papers` | List/search papers |
| POST | `/api/papers/upload` | Upload and extract a PDF |
| GET | `/api/papers/{id}` | Paper metadata |
| GET | `/api/papers/{id}/pages` | Extracted page text |
| DELETE | `/api/papers/{id}` | Delete a paper |
| POST | `/api/ask` | Ask across 1–5 papers |
| POST | `/api/papers/{id}/summary` | Generate evidence-based summary |
| GET | `/api/collections` | List collections |
| POST | `/api/collections` | Create a collection |
| POST | `/api/collections/{id}/papers` | Add a paper to a collection |
| GET | `/api/collections/{id}/papers` | List papers in a collection |

## Privacy and copyright

PDFs and extracted text are stored locally under `data/`. If an AI provider is configured, selected retrieved excerpts are sent to that provider to generate an answer. Review the provider's data-handling terms before using it.

Only upload papers you are legally permitted to use. Respect publisher copyright, licenses, and institutional policies.

## Roadmap

- [ ] Semantic retrieval with sentence-transformers and pgvector
- [ ] Hybrid lexical + vector search and reranking
- [ ] OCR for scanned documents
- [ ] DOI and Crossref metadata enrichment
- [ ] Multi-paper comparison matrix
- [ ] Structured extraction of methods, models, treatments, and outcomes
- [ ] Citation export (BibTeX, RIS, Vancouver)
- [ ] Authentication and private workspaces
- [ ] Automated tests and GitHub Actions
- [ ] Docker deployment

## Contributing

Issues and pull requests are welcome. For substantial changes, open an issue first to discuss the proposal. Do not commit API keys, private papers, personal data, or runtime database files.

## License

MIT. See [LICENSE](LICENSE).
