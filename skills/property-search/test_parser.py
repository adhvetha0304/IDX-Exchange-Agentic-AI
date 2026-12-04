import unittest
from parser import parse_property_query


class ParserTests(unittest.TestCase):
    def test_price_formats(self):
        cases = [
            ("Find single family homes in Irvine under $2 million.", 2000000),
            ("Under $2M.", 2000000),
            ("Under $1.5 million.", 1500000),
            ("Under $500k.", 500000),
            ("Under $2,000,000.", 2000000),
            ("Under $750 thousand.", 750000),
            ("My budget is $2 million", 2000000),
            ("Budget of $1.5M", 1500000)
        ]

        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual(
                    parse_property_query(query)["maxPrice"],
                    expected
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
