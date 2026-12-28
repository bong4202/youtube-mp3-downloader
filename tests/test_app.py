import importlib.util
import unittest
from pathlib import Path


class ApplicationImportTests(unittest.TestCase):
    def test_module_imports(self) -> None:
        script = Path(__file__).resolve().parents[1] / "youtube_playlist_to_mp3.py"
        spec = importlib.util.spec_from_file_location("youtube_playlist_to_mp3", script)
        module = importlib.util.module_from_spec(spec)
        self.assertIsNotNone(spec.loader)
        spec.loader.exec_module(module)
        self.assertTrue(callable(module.main))


if __name__ == "__main__":
    unittest.main()
