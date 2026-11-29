import sqlite3
import unittest
from unittest.mock import Mock

from documents import chunk_document
from rag_index import initialize_index, build_index, retrieve_chunks
from rag_service import answer_question


class RAGTests(unittest.TestCase):

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        initialize_index(self.connection)
        self.model = "offline-test"
        self.chunks = chunk_document(
            "DOM means Days on Market.", "test.txt"
        )

    def tearDown(self):
        self.connection.close()

    def test_chunk_size(self):
        chunks = chunk_document("abcde" * 260, "test.txt")
        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(len(c["text"]) <= 600 for c in chunks))

    def test_overlap(self):
        chunks = chunk_document("abcde" * 260, "test.txt")
        self.assertEqual(chunks[0]["text"][-100:], chunks[1]["text"][:100])

    def test_cache(self):
        embedder = Mock(return_value=[1, 0])
        build_index(self.connection, self.chunks, self.model, embedder)
        build_index(self.connection, self.chunks, self.model, embedder)
        self.assertEqual(embedder.call_count, 1)

    def test_top_four(self):
        chunks = [
            chunk_document(str(i), f"test-{i}.txt")[0]
            for i in range(1, 7)
        ]
        build_index(
            self.connection, chunks, self.model,
            lambda text: [int(text), 1]
        )
        results = retrieve_chunks(
            self.connection, [1, 0], self.model,
            {c["id"] for c in chunks}
        )
        self.assertEqual(
            [r["source"] for r in results],
            ["test-6.txt", "test-5.txt", "test-4.txt", "test-3.txt"]
        )

    def test_missing_knowledge(self):
        result = answer_question(
            self.connection, "What does DOM mean?", [], self.model
        )
        self.assertEqual(result["status"], "knowledge_missing")

    def test_incomplete_index(self):
        result = answer_question(
            self.connection, "What does DOM mean?",
            self.chunks, self.model
        )
        self.assertEqual(result["status"], "index_incomplete")

    def test_disabled_models(self):
        build_index(
            self.connection, self.chunks, self.model,
            lambda text: [1, 0]
        )
        result = answer_question(
            self.connection, "What does DOM mean?",
            self.chunks, self.model
        )
        self.assertEqual(result["status"], "model_disabled")

    def test_answer_and_sources(self):
        build_index(
            self.connection, self.chunks, self.model,
            lambda text: [1, 0]
        )
        result = answer_question(
            self.connection, "What does DOM mean?",
            self.chunks, self.model,
            lambda text: [1, 0],
            lambda prompt: "DOM means Days on Market."
        )
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["answer"], "DOM means Days on Market.")
        self.assertEqual(result["sources"], ["test.txt"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
