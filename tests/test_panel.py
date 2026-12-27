"""离线对话图，防止误发问题、未揭牌面或用户资料。"""
import re
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import panel
import west

_NS = "{http://www.w3.org/2000/svg}"
_CARD = {"name": "圣杯国王", "direction": "逆位", "line": "等对方把话说完"}


class PanelTest(unittest.TestCase):
    def snapshot(self, kind, **fields):
        art = panel.svg(kind, dict(fields, birth="秘密出生地", topic="私人话题",
                                   profile="隐私资料"))
        self.assertEqual(art, panel.svg(kind, fields))
        root = ET.fromstring(art)
        self.assertEqual(root.tag, _NS+"svg")
        self.assertEqual(root.get("viewBox"), "0 0 1080 1440")
        self.assertNotRegex(art, "秘密出生地|私人话题|隐私资料")
        self.assertNotRegex(art, r"<(?:script|image|use|foreignObject|a)\b|href|onload")
        self.assertFalse(set(re.findall(r"url\(#(\w+)\)", art)) -
                         set(re.findall(r'id="(\w+)"', art)))
        return [node.text for node in root.iter(_NS+"text")]

    def test_first_visit(self):
        text = "".join(self.snapshot("welcome"))
        for word in ("八字", "出生日期", "公历或农历", "闰月", "城市", "时区", "不详", "私聊"):
            self.assertIn(word, text)
        self.assertNotRegex(panel.svg("welcome"), "西玄|星座|合看|牌阵|塔罗|选流派")

    def test_chart_with_unknown_fields(self):
        full = ["庚午", "辛巳", "庚辰", "癸未"]
        t = self.snapshot("chart", pillars=full, element="金", nickname="小刘", date="1990-05-15")
        for label in ["年柱", "月柱", "日柱", "时柱", "木 0", "火 2", "土 2", "金 3", "水 1"]:
            self.assertIn(label, t)
        self.assertIn("庚金日主", "".join(t))
        self.assertNotRegex("".join(t), "小刘|1990")
        t = self.snapshot("chart", pillars=["", "", "庚辰", ""], element="金")
        self.assertEqual(t.count("—"), 6)
        self.assertIn("2 字", "".join(t))
        self.assertIn("土 1", t)
        self.assertIn("金 1", t)
        self.assertNotIn("癸", t)

    def test_chart_must_be_valid(self):
        for pillars, elem in ((["", "", "", ""], "金"), (["甲子", "", "辛卯", "甲丑"], "金"),
                              (["甲子", "", "庚辰", ""], "木"), (["戊戌"], "土"), (None, "金"),
                              (["<script>", "", "庚辰", ""], "金")):
            with self.assertRaises(ValueError):
                panel.svg("chart", dict(pillars=pillars, element=elem))

    def test_deck_never_exposes_candidates(self):
        for count, expected in [(1, "左中右"), (3, "123456")]:
            text = self.snapshot("deck", count=count, cards=[_CARD], options=["S01:U"])
            for label in expected:
                self.assertIn(label, text)
            self.assertNotRegex("".join(text), r"圣杯|逆位|S01:U")

    def test_lot_lines_and_escaping(self):
        lines = ["一" * 15, "霜重", "日暖", "柳青", "山静", "风轻"]
        text = self.snapshot("lots", number=13, title="<g>&\x00\u202e", lines=lines)
        self.assertIn("<g>&", text)
        self.assertEqual(text[-7:-1], lines)
        self.assertIn("第 13 签", text)

    def test_orientation_and_positions(self):
        row = dict(_CARD, name="月亮", direction="正位", question="私人话题")
        self.assertIn("正位", self.snapshot("spread", cards=[row]))
        text = self.snapshot("spread", cards=[_CARD,row,dict(row,name="魔术师")])
        self.assertEqual([s.split()[0] for s in text if s.endswith(("正位", "逆位"))],
                         ["现状", "阻力", "下一步"])

    def test_deck_art(self):
        for card in west._deck().values():
            name = card["name"]
            self.assertTrue(any(k in name for k in panel._GLYPHS), name)
            art = panel.svg("spread", {"cards": [dict(_CARD, name=name)]})
            self.assertIn(name, "".join(ET.fromstring(art).itertext()))

    def test_invalid_input(self):
        for kind, data in (("unknown", {}), ("deck", {"count": True}), ("deck", {"count": 6}),
                           ("lots", {"number": 1, "title": "长签", "lines": ["风" * 16]}),
                           ("lots", {"number": 1, "title": "多行", "lines": ["风"] * 7}),
                           ("lots", {"number": -1, "title": "缺", "lines": []}),
                           ("spread", {"cards": [_CARD] * 2}),
                           ("spread", {"cards": [dict(_CARD,direction="未知")]}),
                           ("spread", {"cards": [dict(_CARD,line="风" * 14)]})):
            with self.subTest(kind=kind, data=data), self.assertRaises(ValueError):
                panel.svg(kind, data)
