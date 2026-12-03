import unittest
from unittest.mock import Mock, patch
from threading import Barrier

from router import detect_intents, AGENTS
from orchestrator import AgentRegistry, orchestrate, split_mixed_request
from session import Session
from email_draft import draft_email
from assistant_runtime import Assistant, call_agent


class OrchestratorTests(unittest.TestCase):

    def test_intents(self):
        cases = [
            ("Find homes in Irvine", ["propertySearchAgent"]),
            ("Show market trends in Irvine", ["marketStatsAgent"]),
            ("Recommend similar homes", ["recommendationAgent"]),
            ("What does DOM mean?", ["ragAgent"]),
            ("What is DOM?", ["ragAgent"]),
            ("What is the median sold price and average days on market in Irvine?", ["marketStatsAgent"]),
            ("What is average DOM in Irvine?", ["marketStatsAgent"]),
            ("Explain days on market", ["ragAgent"]),
            ("What columns are in california_sold?", ["ragAgent"]),
            ("Draft an email", ["emailDraftAgent"]),
            ("Send an email", ["emailDraftAgent"]),
            ("Hello", [])
        ]

        for message, expected in cases:
            with self.subTest(message=message):
                self.assertEqual(detect_intents(message), expected)

    def test_invalid_input(self):
        for message in [None, "", 123, "x" * 501]:
            with self.assertRaises(ValueError):
                detect_intents(message)

    def test_registry(self):
        registry = AgentRegistry()

        for name in AGENTS:
            registry.register(name, lambda value: {"status": "ready"})

        self.assertEqual(set(registry.agents), {
            "propertySearchAgent",
            "marketStatsAgent",
            "recommendationAgent",
            "ragAgent",
            "emailDraftAgent",
            "semanticSearchAgent"
        })

        with self.assertRaises(ValueError):
            registry.register("unknown", lambda value: {})

        with self.assertRaises(ValueError):
            registry.register(AGENTS[0], lambda value: {})

    def test_mixed_request(self):
        message = "Find single family homes in Irvine under $2 million and show market trends"

        result = split_mixed_request(message)

        self.assertEqual(
            result["propertySearchAgent"],
            "Find single family homes in Irvine under $2 million"
        )

        self.assertEqual(
            result["marketStatsAgent"],
            "show market trends in Irvine"
        )

    def test_separate_locations(self):
        result = split_mixed_request(
            "Find homes in Irvine and show market trends in Anaheim"
        )

        self.assertEqual(
            result["marketStatsAgent"],
            "show market trends in Anaheim"
        )

    def test_parallel_execution(self):
        registry = AgentRegistry()
        barrier = Barrier(2)

        def handler(message):
            barrier.wait(timeout=5)
            return {"status": "ready"}

        registry.register("propertySearchAgent", handler)
        registry.register("marketStatsAgent", handler)

        result = orchestrate(
            "Find homes in Irvine and show market trends", registry
        )

        self.assertEqual(result["status"], "ready")

    def test_partial_failure(self):
        registry = AgentRegistry()

        registry.register(
            "propertySearchAgent",
            Mock(return_value={"status": "ready"})
        )

        registry.register(
            "marketStatsAgent",
            Mock(side_effect=RuntimeError())
        )

        result = orchestrate(
            "Find homes in Irvine and show market trends", registry
        )

        self.assertEqual(result["status"], "partial")
        self.assertEqual(
            result["results"]["marketStatsAgent"]["status"], "error"
        )

    def test_recommendation_handoff(self):
        registry = AgentRegistry()
        session = Session()

        registry.register(
            "propertySearchAgent",
            Mock(return_value={
                "status": "ready",
                "listingCards": [
                    "Synthetic home A\nInternal ID: 101",
                    "Synthetic home B\nInternal ID: 202"
                ]
            })
        )

        recommend = Mock(return_value={"status": "index_incomplete"})

        registry.register("recommendationAgent", recommend)

        orchestrate("Find homes in Irvine", registry, session)

        self.assertEqual(session.lastResults, [101, 202])

        result = orchestrate(
            "Similar to the second one", registry, session
        )

        recommend.assert_called_once_with(202)

        self.assertEqual(
            result["results"]["recommendationAgent"]["status"],
            "index_incomplete"
        )

    def test_invalid_selection(self):
        session = Session()
        session.lastResults = [101, 202]

        self.assertIsNone(session.select_listing("Similar to property 8"))
        self.assertIsNone(session.select_listing("Internal ID 999"))
        self.assertIsNone(session.select_listing("Recommend similar homes"))

    def test_session_isolation(self):
        first = Session()
        second = Session()

        first.lastResults = [101]

        self.assertEqual(second.lastResults, [])

        first.reset()

        self.assertEqual(first.lastResults, [])

    def test_email_draft(self):
        result = draft_email(
            "Send an email",
            ["Synthetic home A"],
            "Synthetic market summary"
        )

        self.assertEqual(result["status"], "ready")
        self.assertFalse(result["sent"])
        self.assertTrue(result["requiresApproval"])
        self.assertIn("Synthetic home A", result["body"])
        self.assertIn("Synthetic market summary", result["body"])

    def test_missing_email_context(self):
        result = draft_email("Draft an email")

        self.assertEqual(result["status"], "followup")
        self.assertFalse(result["sent"])

    def test_agent_allowlist(self):
        with patch("assistant_runtime.subprocess.run") as run:
            with self.assertRaises(ValueError):
                call_agent("unknown", "test")

            run.assert_not_called()

    def test_all_agents_connected(self):
        assistant = Assistant()
        self.assertEqual(set(assistant.registry.agents), set(AGENTS))


if __name__ == "__main__":
    unittest.main(verbosity=2)
