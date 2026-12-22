import unittest
import tempfile
from pathlib import Path

import fitz

from app import (
    tokenize,
    chunks_for_pages,
    retrieve_pages,
    extract_pdf,
)


class ResearchMateTests(unittest.TestCase):

    def test_tokenize(self):
        result = tokenize("Inflammation activates immune cells")

        self.assertIn("inflammation", result)
        self.assertIn("immune", result)
        self.assertIn("cells", result)

    def test_chunks_for_pages(self):
        pages = [
            {
                "page": 1,
                "text": "Scientific research studies inflammation and immune responses. " * 30
            }
        ]

        chunks = chunks_for_pages(
            pages,
            max_chars=300,
            overlap=50
        )

        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0]["page"], 1)

    def test_retrieve_pages(self):
        pages = [
            {
                "page": 1,
                "text": (
                    "Inflammation activates macrophages and increases "
                    "cytokine production during immune responses. "
                ) * 5
            },
            {
                "page": 2,
                "text": (
                    "Photosynthesis converts light energy into chemical "
                    "energy in plants. "
                ) * 5
            }
        ]

        results = retrieve_pages(
            pages,
            "How does inflammation affect macrophages?"
        )

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["page"], 1)

    def test_extract_pdf(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "test.pdf"

            doc = fitz.open()
            page = doc.new_page()

            page.insert_textbox(
                fitz.Rect(50, 50, 550, 750),
                "Scientific research examines inflammation, immune responses, "
                "macrophage activation and cytokine production. " * 5
            )

            doc.save(pdf_path)
            doc.close()

            page_count, pages = extract_pdf(pdf_path)

            self.assertEqual(page_count, 1)
            self.assertGreater(len(pages), 0)
            self.assertIn("inflammation", pages[0]["text"].lower())

    def test_empty_pdf_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "empty.pdf"

            doc = fitz.open()
            doc.new_page()
            doc.save(pdf_path)
            doc.close()

            with self.assertRaises(ValueError):
                extract_pdf(pdf_path)


if __name__ == "__main__":
    unittest.main()
