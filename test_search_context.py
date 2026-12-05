import unittest
from urllib.parse import urlsplit, parse_qs
from natural_search import search_category, google_url

class SearchContextTests(unittest.TestCase):
    def test_images(self):
        for text in ("Go to Images tab", "गो टू इमेज तब", "गो टू इमेज टैब",
                     "open images", "इमेज टॅब उघड", "switch to the images tab"):
            with self.subTest(text=text):
                self.assertEqual(search_category(text), "images")
    def test_other_categories(self):
        for text, expected in (("go to videos tab", "videos"), ("open news tab", "news"),
                               ("shopping tab", "shopping"), ("go to all results", "all")):
            self.assertEqual(search_category(text), expected)
    def test_unrelated(self):
        for text in ("open YouTube", "search images of cats", "don't open images"):
            self.assertIsNone(search_category(text))
    def test_preserve_query(self):
        for cat, expected in (("images", "isch"), ("videos", "vid"), ("news", "nws")):
            params = parse_qs(urlsplit(google_url("3d model for website", cat)).query)
            self.assertEqual(params["q"], ["3d model for website"])
            self.assertEqual(params["tbm"], [expected])

if __name__ == "__main__":
    unittest.main()
