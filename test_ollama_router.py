import unittest
from ollama_router import choose_model, validated_plan

class RouterTests(unittest.TestCase):
    def test_model(self):
        self.assertEqual(choose_model([{"name":"nomic-embed-text:latest","size":20},{"name":"qwen2.5-coder:1.5b","size":1000}]), "qwen2.5-coder:1.5b")
    def test_override(self):
        self.assertEqual(choose_model([{"name":"llama:latest"}], "llama"), "llama:latest")
    def test_plan(self):
        self.assertEqual(validated_plan({"action":"open_app","target":"chrome"}, ["Chrome"]), ("open","Chrome"))
        self.assertEqual(validated_plan({"action":"control","target":"scroll down"}, []), ("control","scroll down"))
        self.assertIsNone(validated_plan({"action":"control","target":"format disk"}, []))
        self.assertIsNone(validated_plan({"action":"open_app","target":"unknown"}, ["Chrome"]))
        self.assertIsNone(validated_plan({"action":"shell","target":"cmd"}, []))

if __name__ == "__main__":
    unittest.main()
