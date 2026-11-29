import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from scoring import structured_similarity, calculate_similarity_score
from comp_validation import validate_with_comps
from recommendation_worker import validate_request
import recommendation_service as service


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.target = {
            "id": 1,
            "L_ListingID": "TEST-1",
            "L_City": "Irvine",
            "L_SystemPrice": 1000000,
            "L_Keyword2": 3,
            "LM_Int2_3": 2000
        }

    def test_structured_score(self):
        self.assertEqual(structured_similarity(self.target, self.target), 60)
        self.assertEqual(structured_similarity({}, {}), 0)

    def test_hybrid_score(self):
        result = calculate_similarity_score(
            self.target, self.target, [1, 0], [1, 0]
        )
        self.assertEqual(result["totalScore"], 100)

    def test_comparable_price(self):
        connection = MagicMock()
        connection.cursor.return_value.fetchone.return_value = {
            "avg_ppsf": 500,
            "comp_count": 10
        }

        result = validate_with_comps(connection, "Irvine", 2000, 1100000)

        self.assertEqual(result["comp_price"], 1000000)
        self.assertEqual(result["delta_pct"], 10)
        self.assertEqual(result["comp_count"], 10)

    def test_empty_comparables(self):
        connection = MagicMock()
        connection.cursor.return_value.fetchone.return_value = {
            "avg_ppsf": None,
            "comp_count": 0
        }

        result = validate_with_comps(connection, "Irvine", 2000, 1000000)
        self.assertEqual(result["status"], "insufficient_comps")
        self.assertIsNone(result["comp_price"])

    def test_top_five(self):
        rows = [
            {
                **self.target,
                "id": i,
                "L_ListingID": f"TEST-{i}"
            }
            for i in range(2, 9)
        ]

        with patch.object(service, "get_target_listing", return_value=self.target), patch.object(service, "iter_candidates", return_value=rows), patch.object(service, "get_vector", side_effect=lambda store, row, model: [10 - row["id"], 1]), patch.object(service, "validate_with_comps", return_value={"status": "ready"}) as comps:
            result = service.recommend_properties(None, None, 1)

        self.assertEqual(result["status"], "ready")
        self.assertEqual(len(result["results"]), 5)
        self.assertEqual([row["listing_id"] for row in result["results"]], ["2", "3", "4", "5", "6"])
        self.assertEqual(comps.call_count, 5)

    def test_incomplete_index(self):
        with patch.object(service, "get_target_listing", return_value=self.target), patch.object(service, "get_vector", return_value=None):
            result = service.recommend_properties(None, None, 1)

        self.assertEqual(result["status"], "index_incomplete")
        self.assertEqual(result["results"], [])

    def test_missing_target(self):
        with patch.object(service, "get_target_listing", return_value=None):
            result = service.recommend_properties(None, None, 1)

        self.assertEqual(result["status"], "not_found")

    def test_request_validation(self):
        request_id = "a" * 32

        self.assertEqual(
            validate_request({"requestId": request_id, "listingId": 1}),
            (request_id, 1)
        )

        for invalid in [0, -1, True, "1", 1.5]:
            with self.assertRaises(ValueError):
                validate_request({
                    "requestId": request_id,
                    "listingId": invalid
                })

        with self.assertRaises(ValueError):
            validate_request({
                "requestId": request_id,
                "listingId": 1,
                "sql": "SELECT"
            })


if __name__ == "__main__":
    unittest.main(verbosity=2)
