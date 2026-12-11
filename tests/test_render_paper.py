"""Offline reader checks using fictional fixtures only."""
import importlib.util
from html.parser import HTMLParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote

from mingli_paired.views import prepare

PROJECT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("render_paper", PROJECT / "scripts/render_paper.py")
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.links = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "a":
            self.links.append(unquote(dict(attrs)["href"]))


class ReaderTest(unittest.TestCase):
    def test_two_methods_and_index_without_keys(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for method in ("bazi", "ziwei"):
                prepare(PROJECT / "examples/synthetic", root / "forms" / method, method, "demo")
            index = reader.render_collection(root / "forms", root / "pages")
            parser = Markup()
            parser.feed(index.read_text(encoding="utf8"))
            self.assertEqual(len(parser.links), 2)
            for name in parser.links:
                text = (index.parent / name).read_text(encoding="utf8")
                self.assertIn("T01", text)
                self.assertLess(text.index("T01"), text.index("T02"))
                child = Markup()
                child.feed(text)
                self.assertEqual(child.tags.count("details"), 2)
                self.assertEqual(child.links, [index.name])
                self.assertFalse(set(child.tags) & {"script", "form", "input", "iframe", "img"})
                self.assertIn("四柱" if "bazi" in name else "十二宫", text)

    def test_refuses_changed_packet_and_escapes_question_text(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            prepare(PROJECT / "examples/synthetic", root / "paper", "bazi", "demo")
            form, packets = reader.checked_paper(root / "paper")
            packets[0]["questions"][0]["question"] = '<script>alert("x")</script>'
            self.assertIn("&lt;script&gt;", reader.paper_html(form, packets))
            packet_path = root / "paper/packets/C901.json"
            packet_path.write_text(json.dumps(packets[0]), encoding="utf8")
            with self.assertRaises(ValueError):
                reader.checked_paper(root / "paper")


if __name__ == "__main__":
    unittest.main()
