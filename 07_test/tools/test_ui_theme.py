"""Check title settings without a screenpack or artwork."""
from importlib.util import find_spec
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "05_generate" / "tools"))
import ui_theme


@unittest.skipUnless(find_spec("PIL"), "needs Pillow")
class TitleSettingsTest(unittest.TestCase):
    def test_logo_settings(self):
        with TemporaryDirectory() as directory, patch.object(ui_theme, "PIPE", directory):
            theme = Path(ui_theme.folder("Test"))
            theme.mkdir(parents=True)
            for settings, errors in [
                (ui_theme.INI % "Test", 0),
                ("[title]\nlogo_box =\nlogo_middle =", 0),
                ("[title]\nlogo_middle = -10, 0", 0),
                ("[title]\nlogo_box = 0, 300", 1),
                ("[title]\nlogo_box = 760, -1", 1),
                ("[title]\nlogo_box = inf, 300\nlogo_middle = 640, nan", 2),
            ]:
                with self.subTest(settings=settings):
                    (theme / "theme.ini").write_text(settings, encoding="utf-8")
                    with patch("builtins.print"):
                        self.assertEqual(ui_theme.check("Test"), errors)


if __name__ == "__main__":
    unittest.main()
