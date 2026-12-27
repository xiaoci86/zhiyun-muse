"""山水横幅应可嵌入日签，离线使用，不扰动外部随机数。"""
from datetime import date
from pathlib import Path
import random
import re
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import scenery

_ELEMENTS = "金木水火土"
_SEED = date(2026, 12, 27).toordinal()


class SceneryTest(unittest.TestCase):
    def test_distinct_and_repeatable(self):
        before = random.getstate()
        scenes = set()
        for element in _ELEMENTS:
            scene = scenery.art(element, _SEED)
            self.assertEqual(scene, scenery.art(element, _SEED))
            self.assertNotEqual(scene, scenery.art(element, _SEED + 1))
            scenes.add(tuple(re.findall(r'<path d="([^"]+)"', scene)))
        self.assertEqual(len(scenes), len(_ELEMENTS))
        self.assertEqual(before, random.getstate())

    def test_static_svg_fragment(self):
        for element in _ELEMENTS:
            with self.subTest(element=element):
                data = scenery.art(element, _SEED)
                root = ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{data}</svg>')
                self.assertNotRegex(data, r"<(?:svg|text|script|image|use|foreignObject|filter|a)\b|href|onload")
                ids = [n.get("id") for n in root.iter() if "id" in n.attrib]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(key.startswith("sc") for key in ids))
                self.assertEqual(set(re.findall(r"url\(#(\w+)\)", data)), set(ids))
                bounds = root.find(".//{*}clipPath/{*}rect")
                self.assertEqual((bounds.get("width"), bounds.get("height")), ("1080", "520"))

    def test_compact(self):
        for element in _ELEMENTS:
            for day in range(12):
                self.assertLess(len(scenery.art(element, _SEED + day).encode("utf-8")), 65000)

    def test_invalid_input(self):
        for args in [(None, _SEED), ("星", _SEED), ("金", True), ("火", "4"), (["水"], _SEED)]:
            with self.assertRaises(ValueError):
                scenery.art(*args)


if __name__ == "__main__":
    unittest.main()
