from __future__ import annotations

import os
import re
import sqlite3
import uuid
import math

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import fitz
import httpx

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
UPLOADS = DATA / "uploads"
DB_PATH = DATA / "researchmate.db"

UPLOADS.mkdir(parents=True, exist_ok=True)

MAX_BYTES = 25 * 1024 * 1024
UPLOAD_CHUNK_SIZE = 1024 * 1024

app = FastAPI(
    title="ResearchMate",
    description="Evidence-first scientific paper assistant",
    version="2.0.0"
)

app.mount(
    "/static",
    StaticFiles(directory=ROOT / "static"),
    name="static"
)


# ==========================================
# DATABASE
# ==========================================

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with db() as conn:

        conn.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            title TEXT NOT NULL,
            authors TEXT DEFAULT '',
            year TEXT DEFAULT '',
            page_count INTEGER NOT NULL,
            extracted_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS collections (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS paper_collections (
            paper_id TEXT NOT NULL
                REFERENCES papers(id) ON DELETE CASCADE,
            collection_id TEXT NOT NULL
                REFERENCES collections(id) ON DELETE CASCADE,
            PRIMARY KEY(paper_id, collection_id)
        )
        """)


init_db()


# ==========================================
# PDF EXTRACTION
# ==========================================

def extract_pdf(path: Path) -> tuple[int, list[dict]]:

    pages = []

    with fitz.open(path) as doc:

        for index, page in enumerate(doc):

            text = re.sub(
                r"\s+",
                " ",
                page.get_text("text")
            ).strip()

            if text:
                pages.append({
                    "page": index + 1,
                    "text": text
                })

        count = doc.page_count

    if not pages or sum(len(p["text"]) for p in pages) < 40:

        raise ValueError(
            "This PDF has no readable text. "
            "Scanned PDFs need OCR, which is not included yet."
        )

    return count, pages


# ==========================================
# PAPER DATABASE HELPERS
# ==========================================

def row_paper(paper_id: str):

    with db() as conn:

        row = conn.execute(
            "SELECT * FROM papers WHERE id=?",
            (paper_id,)
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Paper not found")

    return dict(row)


def public_paper(row):

    return {
        k: row[k]
        for k in (
            "id",
            "filename",
            "title",
            "authors",
            "year",
            "page_count",
            "created_at"
        )
    }


# ==========================================
# TEXT PROCESSING
# ==========================================

STOPWORDS = set("""
a an the and or but if then than of in on at to for from by with without into about
is are was were be been being it its this that these those their they them we our you
can could may might should would have has had do does did using used use based also
""".split())


def tokenize_terms(text: str) -> list[str]:
    """
    Return individual terms while preserving their frequency.

    Unlike the original tokenize() function, this function
    does not remove duplicate terms.

    BM25 needs term frequency to calculate relevance.
    """

    return [
        word
        for word in re.findall(
            r"[a-z0-9][a-z0-9-]{2,}",
            text.lower()
        )
        if word not in STOPWORDS
    ]


def tokenize(text: str) -> set[str]:
    """
    Preserve the original tokenizer interface for compatibility
    with existing application code and tests.
    """

    return set(tokenize_terms(text))


def chunks_for_pages(
    pages: list[dict],
    max_chars: int = 1100,
    overlap: int = 160
):

    chunks = []

    for p in pages:

        text = p["text"]
        start = 0

        while start < len(text):

            end = min(
                len(text),
                start + max_chars
            )

            if end < len(text):

                boundary = text.rfind(
                    ". ",
                    start + max_chars // 2,
                    end
                )

                if boundary > start:
                    end = boundary + 1

            piece = text[start:end].strip()

            if len(piece) > 35:

                chunks.append({
                    "page": p["page"],
                    "text": piece
                })

            if end >= len(text):
                break

            start = max(
                start + 1,
                end - overlap
            )

    return chunks


# ==========================================
# BM25 RETRIEVAL
# ==========================================

def bm25_score(
    query_terms: list[str],
    document_terms: list[str],
    document_frequency: Counter,
    total_documents: int,
    average_document_length: float,
    k1: float = 1.5,
    b: float = 0.75
) -> float:
    """
    Calculate the BM25 relevance score of one document.

    k1 controls term-frequency saturation.
    b controls document-length normalization.
    """

    if not query_terms or not document_terms or total_documents == 0:
        return 0.0

    term_frequency = Counter(document_terms)
    query_frequency = Counter(query_terms)

    document_length = len(document_terms)

    score = 0.0

    for term, query_count in query_frequency.items():

        tf = term_frequency.get(term, 0)

        if tf == 0:
            continue

        df = document_frequency.get(term, 0)

        idf = math.log(
            1 + (
                total_documents - df + 0.5
            ) / (
                df + 0.5
            )
        )

        denominator = tf + k1 * (
            1 - b + b * (
                document_length / max(
                    average_document_length,
                    1.0
                )
            )
        )

        term_score = idf * (
            tf * (k1 + 1)
        ) / denominator

        score += term_score * query_count

    return score


def retrieve_pages(
    pages: list[dict],
    question: str,
    limit: int = 7
):
    """
    Retrieve relevant PDF passages using BM25.

    Steps:
    1. Tokenize the question.
    2. Split PDF pages into chunks.
    3. Calculate term frequencies.
    4. Calculate document frequencies.
    5. Calculate BM25 scores.
    6. Return the highest-ranking passages.
    """

    query_terms = tokenize_terms(question)

    if not query_terms:
        return []

    chunks = chunks_for_pages(pages)

    if not chunks:
        return []

    documents = []

    for chunk in chunks:

        terms = tokenize_terms(chunk["text"])

        if terms:
            documents.append({
                "chunk": chunk,
                "terms": terms
            })

    if not documents:
        return []

    total_documents = len(documents)

    document_frequency = Counter()

    for document in documents:

        unique_terms = set(document["terms"])

        document_frequency.update(unique_terms)

    average_document_length = (
        sum(
            len(document["terms"])
            for document in documents
        ) / total_documents
    )

    ranked = []

    for document in documents:

        score = bm25_score(
            query_terms=query_terms,
            document_terms=document["terms"],
            document_frequency=document_frequency,
            total_documents=total_documents,
            average_document_length=average_document_length
        )

        if score > 0:

            ranked.append((
                score,
                document["chunk"]
            ))

    ranked.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        {
            "score": round(score, 3),
            **chunk
        }
        for score, chunk in ranked[:limit]
    ]


# ==========================================
# PAGE LOADING
# ==========================================

def load_pages(paper_id: str):

    row = row_paper(paper_id)

    pages = []

    for match in re.finditer(
        r"\[PAGE:(\d+)\]\s*(.*?)(?=\n\[PAGE:\d+\]|\Z)",
        row["extracted_text"],
        re.S
    ):

        pages.append({
            "page": int(match.group(1)),
            "text": match.group(2).strip()
        })

    return row, pages


# ==========================================
# OPTIONAL AI INTEGRATION
# ==========================================

async def call_llm(
    question: str,
    evidence: list[dict]
) -> Optional[str]:

    api_key = os.getenv(
        "OPENAI_API_KEY",
        ""
    ).strip()

    if not api_key:
        return None

    base = os.getenv(
        "OPENAI_BASE_URL",
        "https://api.openai.com/v1"
    ).rstrip("/")

    model = os.getenv(
        "OPENAI_MODEL",
        "gpt-4o-mini"
    )

    excerpts = "\n\n".join(
        f"[Page {e['page']}]\n{e['text']}"
        for e in evidence
    )

    system = (
        "You are ResearchMate, a careful scientific research assistant. "
        "Answer using only the supplied paper excerpts. "
        "Cite claims with exact page references like [Page 4]. "
        "If evidence is missing, say so explicitly. "
        "Never invent authors, methods, results, statistics, or citations."
    )

    async with httpx.AsyncClient(timeout=75) as client:

        response = await client.post(

            f"{base}/chat/completions",

            headers={
                "Authorization": f"Bearer {api_key}"
            },

            json={
                "model": model,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "system",
                        "content": system
                    },
                    {
                        "role": "user",
                        "content": (
                            f"QUESTION:\n{question}\n\n"
                            f"PAPER EXCERPTS:\n{excerpts}"
                        )
                    }
                ]
            }
        )

        response.raise_for_status()

        try:

            data = response.json()

            choices = data.get("choices")

            if not isinstance(choices, list) or not choices:
                return None

            message = choices[0].get("message", {})

            if not isinstance(message, dict):
                return None

            content = message.get("content")

            if not isinstance(content, str):
                return None

            content = content.strip()

            return content if content else None

        except (ValueError, TypeError, KeyError, AttributeError):
            return None


# ==========================================
# MAIN PAGE
# ==========================================

@app.get("/")
def index():

    return FileResponse(
        ROOT / "static" / "index.html"
    )


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "version": "2.0.0",
        "ai_enabled": bool(
            os.getenv("OPENAI_API_KEY", "").strip()
        )
    }


# ==========================================
# LIST PAPERS
# ==========================================

@app.get("/api/papers")
def list_papers(q: str = ""):

    with db() as conn:

        rows = conn.execute(
            """
            SELECT
                p.id,
                p.filename,
                p.title,
                p.authors,
                p.year,
                p.page_count,
                p.created_at,
                GROUP_CONCAT(c.name, ', ') AS collections

            FROM papers p

            LEFT JOIN paper_collections pc
                ON pc.paper_id=p.id

            LEFT JOIN collections c
                ON c.id=pc.collection_id

            WHERE lower(p.title) LIKE ?
               OR lower(p.filename) LIKE ?

            GROUP BY p.id

            ORDER BY p.created_at DESC
            """,

            (
                f"%{q.lower()}%",
                f"%{q.lower()}%"
            )

        ).fetchall()

    return [dict(r) for r in rows]


# ==========================================
# SECURE PDF UPLOAD
# ==========================================

@app.post("/api/papers/upload")
async def upload_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):

        raise HTTPException(
            400,
            "Upload a PDF file."
        )

    chunks = []
    total_size = 0

    while True:

        chunk = await file.read(UPLOAD_CHUNK_SIZE)

        if not chunk:
            break

        total_size += len(chunk)

        if total_size > MAX_BYTES:

            await file.close()

            raise HTTPException(
                413,
                "Maximum PDF size is 25 MB."
            )

        chunks.append(chunk)

    await file.close()

    content = b"".join(chunks)

    if b"%PDF-" not in content[:1024]:

        raise HTTPException(
            400,
            "Invalid PDF file. The uploaded file does not contain a valid PDF header."
        )

    paper_id = str(uuid.uuid4())

    filename = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        Path(file.filename).name
    )

    path = UPLOADS / f"{paper_id}_{filename}"

    path.write_bytes(content)

    try:

        page_count, pages = extract_pdf(path)

    except Exception as exc:

        path.unlink(missing_ok=True)

        raise HTTPException(
            422,
            str(exc)
        )

    first_text = pages[0]["text"] if pages else ""

    title = filename.rsplit(".", 1)[0].replace("_", " ")

    candidates = [
        x.strip()
        for x in re.split(
            r"(?<=[.!?])\s+",
            first_text
        )
        if 18 < len(x.strip()) < 180
    ]

    if candidates:
        title = candidates[0]

    stored = "\n".join(
        f"[PAGE:{p['page']}] {p['text']}"
        for p in pages
    )

    created = datetime.now(timezone.utc).isoformat()

    try:

        with db() as conn:

            conn.execute(
                """
                INSERT INTO papers(
                    id,
                    filename,
                    title,
                    page_count,
                    extracted_text,
                    created_at
                )
                VALUES(?,?,?,?,?,?)
                """,

                (
                    paper_id,
                    filename,
                    title,
                    page_count,
                    stored,
                    created
                )
            )

    except Exception:

        path.unlink(missing_ok=True)
        raise

    return {
        "id": paper_id,
        "filename": filename,
        "title": title,
        "page_count": page_count
    }


# ==========================================
# GET PAPER
# ==========================================

@app.get("/api/papers/{paper_id}")
def get_paper(paper_id: str):

    return public_paper(
        row_paper(paper_id)
    )


# ==========================================
# GET PAPER PAGES
# ==========================================

@app.get("/api/papers/{paper_id}/pages")
def get_paper_pages(paper_id: str):

    row, pages = load_pages(paper_id)

    return {
        "paper": public_paper(row),
        "pages": pages
    }


# ==========================================
# DELETE PAPER
# ==========================================

@app.delete("/api/papers/{paper_id}")
def delete_paper(paper_id: str):

    row_paper(paper_id)

    with db() as conn:

        conn.execute(
            "DELETE FROM papers WHERE id=?",
            (paper_id,)
        )

    for path in UPLOADS.glob(f"{paper_id}_*"):

        path.unlink(missing_ok=True)

    return {
        "deleted": True
    }


# ==========================================
# QUESTION MODEL
# ==========================================

class AskBody(BaseModel):

    paper_ids: list[str] = Field(
        min_length=1,
        max_length=5
    )

    question: str = Field(
        min_length=2,
        max_length=3000
    )


# ==========================================
# ASK QUESTIONS
# ==========================================

@app.post("/api/ask")
async def ask(body: AskBody):

    evidence = []

    for paper_id in body.paper_ids:

        row, pages = load_pages(paper_id)

        for item in retrieve_pages(
            pages,
            body.question,
            limit=5
        ):

            evidence.append({
                "paper_id": paper_id,
                "paper_title": row["title"],
                **item
            })

    evidence.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    evidence = evidence[:12]

    if not evidence:

        return {
            "answer": (
                "I couldn't find a relevant passage in the selected papers. "
                "Try using terminology that appears in the text."
            ),
            "sources": [],
            "mode": "retrieval"
        }

    try:

        answer = await call_llm(
            body.question,
            evidence
        )

    except httpx.HTTPError:

        raise HTTPException(
            502,
            "The AI provider request failed. Please try again later."
        )

    mode = "ai" if answer else "retrieval"

    if not answer:

        answer = (
            "I found these potentially relevant passages. "
            "Configure an API key in `.env` to enable "
            "a synthesized AI response.\n\n"
            +
            "\n\n".join(
                f"• [Page {e['page']}] {e['text']}"
                for e in evidence[:5]
            )
        )

    sources = [
        {
            "paper_id": e["paper_id"],
            "paper_title": e["paper_title"],
            "page": e["page"],
            "score": e["score"],
            "text": e["text"]
        }
        for e in evidence
    ]

    return {
        "answer": answer,
        "sources": sources,
        "mode": mode
    }


# ==========================================
# PAPER SUMMARY
# ==========================================

@app.post("/api/papers/{paper_id}/summary")
async def summarize(paper_id: str):

    row, pages = load_pages(paper_id)

    evidence = retrieve_pages(
        pages,
        "research objective methods study design results findings conclusion limitations",
        12
    )

    if not evidence:

        raise HTTPException(
            422,
            "Could not find enough readable text to summarize."
        )

    try:

        answer = await call_llm(

            "Create a structured summary with headings: "
            "Research question, Methods, Key findings, Limitations. "
            "Cite page numbers.",

            evidence
        )

    except httpx.HTTPError:

        raise HTTPException(
            502,
            "The AI provider request failed. Please try again later."
        )

    if not answer:

        answer = (
            "AI-generated synthesis is not configured. "
            "Relevant passages:\n\n"
            +
            "\n\n".join(
                f"[Page {e['page']}] {e['text']}"
                for e in evidence[:8]
            )
        )

    return {
        "summary": answer,
        "mode": "ai" if answer and os.getenv(
            "OPENAI_API_KEY", ""
        ).strip() and not answer.startswith(
            "AI-generated synthesis is not configured."
        ) else "retrieval"
    }


# ==========================================
# COLLECTIONS
# ==========================================

@app.get("/api/collections")
def list_collections():

    with db() as conn:

        return [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, name, created_at
                FROM collections
                ORDER BY name
                """
            ).fetchall()
        ]


class CollectionBody(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=60
    )


@app.post("/api/collections")
def create_collection(body: CollectionBody):

    name = body.name.strip()

    if len(name) < 2:

        raise HTTPException(
            422,
            "Collection name must contain at least 2 non-space characters."
        )

    collection_id = str(uuid.uuid4())

    try:

        with db() as conn:

            conn.execute(
                """
                INSERT INTO collections(
                    id,
                    name,
                    created_at
                )
                VALUES(?,?,?)
                """,

                (
                    collection_id,
                    name,
                    datetime.now(timezone.utc).isoformat()
                )
            )

    except sqlite3.IntegrityError:

        raise HTTPException(
            409,
            "A collection with that name already exists."
        )

    return {
        "id": collection_id,
        "name": name
    }


class AddToCollection(BaseModel):

    paper_id: str


@app.post("/api/collections/{collection_id}/papers")
def add_to_collection(
    collection_id: str,
    body: AddToCollection
):

    row_paper(body.paper_id)

    with db() as conn:

        exists = conn.execute(
            "SELECT id FROM collections WHERE id=?",
            (collection_id,)
        ).fetchone()

        if not exists:

            raise HTTPException(
                404,
                "Collection not found"
            )

        conn.execute(
            """
            INSERT OR IGNORE INTO paper_collections(
                paper_id,
                collection_id
            )
            VALUES(?,?)
            """,

            (
                body.paper_id,
                collection_id
            )
        )

    return {
        "added": True
    }


@app.get("/api/collections/{collection_id}/papers")
def collection_papers(collection_id: str):

    with db() as conn:

        exists = conn.execute(
            "SELECT id FROM collections WHERE id=?",
            (collection_id,)
        ).fetchone()

        if not exists:

            raise HTTPException(
                404,
                "Collection not found"
            )

        rows = conn.execute(
            """
            SELECT
                p.id,
                p.title,
                p.filename,
                p.page_count,
                p.created_at

            FROM papers p

            JOIN paper_collections pc
                ON pc.paper_id=p.id

            WHERE pc.collection_id=?

            ORDER BY p.created_at DESC
            """,

            (collection_id,)

        ).fetchall()

    return [
        dict(r)
        for r in rows
    ]


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
