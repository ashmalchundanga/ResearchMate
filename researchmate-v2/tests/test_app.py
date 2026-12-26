import unittest
import tempfile
import sys
from pathlib import Path

import fitz
from fastapi.testclient import TestClient

# Add the application directory to Python's import path
APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

import app as app_module

from app import (
    app,
    tokenize,
    tokenize_terms,
    chunks_for_pages,
    retrieve_pages,
    extract_pdf,
    bm25_score,
)


class TestResearchMate(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        # Isolate database and uploads for every test
        app_module.DB_PATH = self.temp_path / "test.db"
        app_module.UPLOADS = self.temp_path / "uploads"
        app_module.UPLOADS.mkdir()

        app_module.init_db()

        self.client = TestClient(app)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_pdf(self, filename="test.pdf"):
        pdf_path = self.temp_path / filename

        doc = fitz.open()
        page = doc.new_page()

        text = (
            "Scientific research examines inflammation, "
            "immune responses, macrophage activation, "
            "and cytokine production. "
        ) * 5

        page.insert_text((50, 100), text)
        doc.save(pdf_path)
        doc.close()

        return pdf_path

    # ---------------- UNIT TESTS ----------------

    def test_tokenize(self):
        result = tokenize(
            "Inflammation activates immune cells"
        )

        self.assertIn("inflammation", result)
        self.assertIn("immune", result)
        self.assertIn("cells", result)

    def test_tokenize_terms_preserves_frequency(self):
        result = tokenize_terms(
            "Inflammation inflammation immune"
        )

        self.assertEqual(
            result.count("inflammation"),
            2
        )

        self.assertIn("immune", result)

    def test_chunks_for_pages(self):
        pages = [{
            "page": 1,
            "text": (
                "Scientific research studies inflammation "
                "and immune responses. "
            ) * 40
        }]

        chunks = chunks_for_pages(
            pages,
            max_chars=300,
            overlap=50
        )

        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0]["page"], 1)
        self.assertIn("text", chunks[0])

    def test_retrieve_pages(self):
        pages = [
            {
                "page": 1,
                "text": (
                    "Inflammation activates macrophages and "
                    "increases cytokine production during "
                    "immune responses. "
                ) * 10
            },
            {
                "page": 2,
                "text": (
                    "Photosynthesis converts light energy "
                    "into chemical energy in plants. "
                ) * 10
            }
        ]

        results = retrieve_pages(
            pages,
            "How does inflammation affect macrophages?"
        )

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["page"], 1)

    def test_bm25_score_is_positive(self):

        score = bm25_score(
            query_terms=[
                "inflammation",
                "macrophages"
            ],
            document_terms=[
                "inflammation",
                "inflammation",
                "macrophages",
                "immune",
                "cells"
            ],
            document_frequency={
                "inflammation": 1,
                "macrophages": 1
            },
            total_documents=3,
            average_document_length=5
        )

        self.assertGreater(score, 0)

    def test_bm25_ranks_relevant_passage_first(self):

        pages = [
            {
                "page": 1,
                "text": (
                    "Mitochondrial oxidative phosphorylation "
                    "produces ATP through electron transport "
                    "and proton gradients. "
                ) * 10
            },
            {
                "page": 2,
                "text": (
                    "Photosynthesis involves chlorophyll, "
                    "light absorption and carbon fixation "
                    "during plant growth. "
                ) * 10
            },
            {
                "page": 3,
                "text": (
                    "Protein purification uses chromatography "
                    "to separate proteins from biological "
                    "samples. "
                ) * 10
            }
        ]

        results = retrieve_pages(
            pages,
            "mitochondrial oxidative phosphorylation ATP synthesis"
        )

        self.assertGreater(len(results), 0)

        self.assertEqual(
            results[0]["page"],
            1
        )

        self.assertGreater(
            results[0]["score"],
            0
        )

    def test_bm25_empty_and_stopword_queries(self):

        pages = [{
            "page": 1,
            "text": (
                "Inflammation activates macrophages and "
                "increases cytokine production. "
            ) * 10
        }]

        empty_results = retrieve_pages(
            pages,
            ""
        )

        stopword_results = retrieve_pages(
            pages,
            "the and or is"
        )

        self.assertEqual(empty_results, [])
        self.assertEqual(stopword_results, [])

    def test_bm25_result_limit_and_order(self):

        pages = [
            {
                "page": 1,
                "text": (
                    "Inflammation activates macrophages "
                    "and increases cytokine production. "
                ) * 10
            },
            {
                "page": 2,
                "text": (
                    "Inflammation causes cytokine release "
                    "during immune responses. "
                ) * 10
            },
            {
                "page": 3,
                "text": (
                    "Photosynthesis converts sunlight "
                    "into chemical energy in plants. "
                ) * 10
            }
        ]

        results = retrieve_pages(
            pages,
            "inflammation macrophages cytokine",
            limit=2
        )

        self.assertLessEqual(
            len(results),
            2
        )

        scores = [
            result["score"]
            for result in results
        ]

        self.assertEqual(
            scores,
            sorted(scores, reverse=True)
        )

    def test_extract_pdf(self):
        pdf_path = self.create_pdf()

        page_count, pages = extract_pdf(pdf_path)

        self.assertEqual(page_count, 1)
        self.assertGreater(len(pages), 0)

        self.assertIn(
            "inflammation",
            pages[0]["text"].lower()
        )

    def test_empty_pdf_rejected(self):
        pdf_path = self.temp_path / "empty.pdf"

        doc = fitz.open()
        doc.new_page()
        doc.save(pdf_path)
        doc.close()

        with self.assertRaises(ValueError):
            extract_pdf(pdf_path)

    # ---------------- API TESTS ----------------

    def test_health_endpoint(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_upload_pdf(self):
        pdf_path = self.create_pdf()

        with open(pdf_path, "rb") as pdf:
            response = self.client.post(
                "/api/papers/upload",
                files={
                    "file": (
                        "research.pdf",
                        pdf,
                        "application/pdf"
                    )
                }
            )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn("id", data)
        self.assertEqual(data["page_count"], 1)

    def test_reject_non_pdf_upload(self):
        response = self.client.post(
            "/api/papers/upload",
            files={
                "file": (
                    "document.txt",
                    b"This is not a PDF",
                    "text/plain"
                )
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_reject_invalid_pdf_header(self):
        response = self.client.post(
            "/api/papers/upload",
            files={
                "file": (
                    "fake.pdf",
                    b"This file does not contain a valid PDF header.",
                    "application/pdf"
                )
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_reject_oversized_pdf(self):
        oversized_content = b"%PDF-" + (
            b"A" * (25 * 1024 * 1024)
        )

        response = self.client.post(
            "/api/papers/upload",
            files={
                "file": (
                    "oversized.pdf",
                    oversized_content,
                    "application/pdf"
                )
            }
        )

        self.assertEqual(response.status_code, 413)

    def test_list_uploaded_papers(self):
        pdf_path = self.create_pdf()

        with open(pdf_path, "rb") as pdf:
            self.client.post(
                "/api/papers/upload",
                files={
                    "file": (
                        "research.pdf",
                        pdf,
                        "application/pdf"
                    )
                }
            )

        response = self.client.get("/api/papers")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_delete_paper(self):
        pdf_path = self.create_pdf()

        with open(pdf_path, "rb") as pdf:
            upload_response = self.client.post(
                "/api/papers/upload",
                files={
                    "file": (
                        "research.pdf",
                        pdf,
                        "application/pdf"
                    )
                }
            )

        paper_id = upload_response.json()["id"]

        response = self.client.delete(
            f"/api/papers/{paper_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["deleted"])

        papers = self.client.get("/api/papers")

        self.assertEqual(len(papers.json()), 0)

    def test_ask_without_relevant_evidence(self):
        pdf_path = self.create_pdf()

        with open(pdf_path, "rb") as pdf:
            upload_response = self.client.post(
                "/api/papers/upload",
                files={
                    "file": (
                        "research.pdf",
                        pdf,
                        "application/pdf"
                    )
                }
            )

        paper_id = upload_response.json()["id"]

        response = self.client.post(
            "/api/ask",
            json={
                "paper_ids": [paper_id],
                "question": "What causes black holes?"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mode"], "retrieval")
        self.assertEqual(response.json()["sources"], [])


if __name__ == "__main__":
    unittest.main()
