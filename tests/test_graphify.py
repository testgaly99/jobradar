"""Prueft die Eingabegrenze der lokalen Graphify-Codekarte."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "graphify_jobradar", Path(__file__).parents[1] / "werkzeuge/graphify_jobradar.py"
)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class GraphifyGrenze(unittest.TestCase):
    def test_netzwerk_ist_abgewiesen(self):
        for event in ("socket.connect", "socket.getaddrinfo", "urllib.Request"):
            with self.subTest(event=event), self.assertRaises(PermissionError):
                tool.kein_netz(event, ())
        tool.kein_netz("open", ())

    def test_nur_erlaubter_quellcode(self):
        for name in ("scraper/main.py", "web/app/api/test/route.ts", "web/lib/test.tsx",
                     "browser-erweiterung/chrome/helfer.mjs", "werkzeuge/test.py",
                     "web/package.json", "web/tsconfig.json"):
            with self.subTest(name=name):
                self.assertTrue(tool.erlaubt(name))

    def test_private_daten_fremdcode_und_ausbruch_bleiben_draussen(self):
        for name in (".env", "web/.env.local", "web/lib/test.env.ts", "web/lib/token.py",
                     "web/lib/private/cv.ts", "web/node_modules/test.js", "web/public/cv.js",
                     "web/tests/fixture.ts", "tests/test.py", "data/cv.py", "docs/plan.md",
                     "supabase/migrations/030.sql", "../scraper/main.py", "/scraper/main.py",
                     "web/lib/../../data/cv.py", "web/lib/secrets.py", "web/lib/id_rsa.py"):
            with self.subTest(name=name):
                self.assertFalse(tool.erlaubt(name))


if __name__ == "__main__":
    unittest.main()
