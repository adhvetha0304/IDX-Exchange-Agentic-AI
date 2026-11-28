import sqlite3
import unittest
from unittest.mock import Mock, patch

import embeddings
import indexer
import service

from similarity import cosine_similarity
from vector_store import initialize_store


class SemanticSearchTests(unittest.TestCase):

    def setUp(self):
        self.store = sqlite3.connect(":memory:")
        initialize_store(self.store)
        self.rows = [
            {
                "id": i,
                "L_ListingID": "synthetic-duplicate",
                "L_Remarks": f"Synthetic property {i}"
            }
            for i in range(1, 7)
        ]
        self.model = "offline-test"

    def tearDown(self):
        self.store.close()

    def test_cosine_similarity(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 0]), 1)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [-1, 0]), -1)

    def test_external_api_disabled(self):
        with patch.object(embeddings, "OpenAI") as client:
            with self.assertRaises(RuntimeError):
                embeddings.get_embedding("Synthetic property", api_key="test")
            client.assert_not_called()

    def test_index_and_search(self):
        vectors = {
            f"Synthetic property {i}": [float(i), 1.0] + [0.0] * 1534
            for i in range(1, 7)
        }

        def fake_embedder(text):
            return next(
                vector for description, vector in vectors.items()
                if text.endswith(description)
            )

        with patch.object(indexer, "iter_active_listings", side_effect=lambda db: iter(self.rows)):
            first = indexer.build_index(None, self.store, fake_embedder, self.model)
            second = indexer.build_index(None, self.store, fake_embedder, self.model)

            self.assertEqual(first["generated"], 6)
            self.assertEqual(second["cached"], 6)
            self.assertTrue(indexer.inspect_coverage(None, self.store, self.model)["completeCoverage"])

        query_embedder = Mock(return_value=[1.0] + [0.0] * 1535)

        with patch.object(service, "iter_active_listings", side_effect=lambda db: iter(self.rows)):
            result = service.search_properties(
                None, self.store, "Mountain view home",
                query_embedder, self.model
            )

            self.assertEqual(result["status"], "ready")
            self.assertEqual(
                [item["listing_id"] for item in result["results"]],
                ["6", "5", "4", "3", "2"]
            )

            self.rows[0]["L_Remarks"] = "Updated synthetic property"
            query_embedder.reset_mock()

            result = service.search_properties(
                None, self.store, "Mountain view home",
                query_embedder, self.model
            )

            self.assertEqual(result["status"], "index_incomplete")
            self.assertEqual(result["coverage"]["missingOrStale"], 1)
            query_embedder.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
