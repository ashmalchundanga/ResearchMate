import unittest
import tempfile
import sys
import os
from pathlib import Path

import fitz
from fastapi.testclient import TestClient


# Add the researchmate-v2 application directory to Python's import path
APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

import app as app_module

from app import (
    app,
    tokenize,
    chunks_for_pages,
    retrieve_pages,
    extract_pdf,
)


class TestResearchMate(unittest.TestCase):

    def setUp(self):
        # Create a temporary database and uploads directory for each test
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_path = Path(self.temp_dir.name)

        self.original_db_path = app_module.DB_PATH
        self.original_uploads = app_module.UPLOADS

        app_module.DB_PATH = self.test_path / "test.db"
        app_module.UPLOADS = self.test_path / "uploads"
        app_module.UPLOADS.mkdir(parents=True, exist_ok=True)

        app_module.init_db()

        self.client = TestClient(app)

    def tearDown(self):
        # Restore original application paths
        self.client.close()

        app_module.DB_PATH = self.original_db_path
        app_module.UPLOADS = self.original_uploads

        self.temp_dir.cleanup()

    def create_pdf(self):
        """Create a temporary PDF containing readable research text."""

        pdf_path = self.test_path / "research.pdf"

        doc = fitz.open()
        page = doc.new_page()

        text = (
            "Scientific research examines inflammation, immune "
            "responses, macrophage activation, cytokine production, "
            "and cellular signalling pathways. "
        ) * 8

        page.insert_text((50, 100), text)

        doc.save(pdf_path)
        doc.close()

        return pdf_path

    # --------------------------------------------------
    # UNIT TESTS
    # --------------------------------------------------

    def test_tokenize(self):
        result = tokenize(
            "Inflammation activates immune cells"
        )

        self.assertIn("inflammation", result)
        self.assertIn("immune", result)
        self.assertIn("cells", result)

    def test_chunks_for_pages(self):
        pages = [
            {
                "page": 1,
                "text": (
                    "Scientific research studies inflammation "
                    "and immune responses. "
                ) * 40
            }
        ]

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
        pdf_path = self.test_path / "empty.pdf"

        doc = fitz.open()
        doc.new_page()
        doc.save(pdf_path)
        doc.close()

        with self.assertRaises(ValueError):
            extract_pdf(pdf_path)

    # --------------------------------------------------
    # API TESTS
    # --------------------------------------------------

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
        self.assertEqual(data["filename"], "research.pdf")
        self.assertEqual(data["page_count"], 1)

    def test_reject_non_pdf(self):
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

    def test_list_papers(self):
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

        self.assertEqual(upload_response.status_code, 200)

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

        get_response = self.client.get(
            f"/api/papers/{paper_id}"
        )

        self.assertEqual(get_response.status_code, 404)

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
                "question": "How do black holes form?"
            }
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["mode"], "retrieval")
        self.assertEqual(data["sources"], [])

    # --------------------------------------------------
    # COLLECTION TESTS
    # --------------------------------------------------

    def test_create_collection(self):
        response = self.client.post(
            "/api/collections",
            json={"name": "Immunology"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Immunology")

    def test_add_paper_to_collection(self):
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

        collection_response = self.client.post(
            "/api/collections",
            json={"name": "Research Papers"}
        )

        collection_id = collection_response.json()["id"]

        response = self.client.post(
            f"/api/collections/{collection_id}/papers",
            json={"paper_id": paper_id}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["added"])

    def test_delete_paper_removes_collection_association(self):
        # Create and upload a PDF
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

        self.assertEqual(upload_response.status_code, 200)

        paper_id = upload_response.json()["id"]

        # Create a collection
        collection_response = self.client.post(
            "/api/collections",
            json={"name": "Test Collection"}
        )

        self.assertEqual(collection_response.status_code, 200)

        collection_id = collection_response.json()["id"]

        # Add the paper to the collection
        add_response = self.client.post(
            f"/api/collections/{collection_id}/papers",
            json={"paper_id": paper_id}
        )

        self.assertEqual(add_response.status_code, 200)

        # Delete the paper
        delete_response = self.client.delete(
            f"/api/papers/{paper_id}"
        )

        self.assertEqual(delete_response.status_code, 200)

        # Verify that the association was automatically deleted
        with app_module.db() as conn:
            association = conn.execute(
                "SELECT * FROM paper_collections WHERE paper_id=?",
                (paper_id,)
            ).fetchone()

        self.assertIsNone(association)


if __name__ == "__main__":
    unittest.main()
