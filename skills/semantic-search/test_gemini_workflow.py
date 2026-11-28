import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import manage_index
from quota import RequestQuota, QuotaExceeded


class GeminiWorkflowTests(unittest.TestCase):
    def test_persistent_quota(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quota.sqlite3"
            quota = RequestQuota(path)

            for _ in range(3):
                quota.reserve(8000)

            restarted = RequestQuota(path)

            with self.assertRaises(QuotaExceeded):
                restarted.reserve(1)

    def test_authorization(self):
        with self.assertRaises(RuntimeError):
            manage_index.make_embedder(
                "test-key", Mock(), "RETRIEVAL_DOCUMENT"
            )

    def test_quota_before_api(self):
        quota = Mock()
        quota.reserve.side_effect = QuotaExceeded("Limit reached")

        with patch.object(manage_index, "get_embedding") as api:
            embed = manage_index.make_embedder(
                "test-key", quota, "RETRIEVAL_QUERY",
                authorized=True
            )

            with self.assertRaises(QuotaExceeded):
                embed("Fictional property")

            quota.reserve.assert_called_once()
            api.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
