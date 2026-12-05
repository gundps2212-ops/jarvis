import unittest
from natural_search import search_intent

class NaturalSearchTests(unittest.TestCase):
    def test_search(self):
        for phrase in ("search AI", "search Google for AI", "search for AI on Google",
                       "search on Google for AI", "Google search AI", "सर्च एआय",
                       "गूगल पर एआय सर्च करो", "एआय सर्च कर", "सर्च कर एआय"):
            with self.subTest(phrase=phrase):
                self.assertEqual(search_intent(phrase), "ai" if phrase.isascii() else "एआय")
    def test_followup(self):
        self.assertEqual(search_intent("search"), "")
        self.assertEqual(search_intent("सर्च कर"), "")
    def test_other_routes(self):
        for phrase in ("what is AI", "open Google", "search YouTube for music", "don't search AI"):
            self.assertIsNone(search_intent(phrase))

if __name__ == "__main__":
    unittest.main()
