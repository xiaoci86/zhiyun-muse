"""东方解读和签号重读。核对计算结果与交互约定，不检验占卜效果。"""
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import orient


BIRTH = dict(date="1990-05-15", calendar="solar", place="杭州",
             tz="Asia/Shanghai", time="14:30")
TOPICS = ("general", "work", "money", "love", "year")


class OrientTest(unittest.TestCase):
    def test_visible_elements_and_privacy(self):
        birth = dict(BIRTH)
        res = orient.reading(birth)
        self.assertEqual(birth, BIRTH)
        self.assertEqual(res["pillars"], "年柱庚午、月柱辛巳、日柱庚辰、时柱癸未")
        self.assertEqual((res["stem"], res["element"]), ("庚", "金"))
        self.assertEqual(res["counts"], {"木": 0, "火": 2, "土": 2, "金": 3, "水": 1})
        self.assertEqual(res["month_relation"], "劫财")
        self.assertIsNone(res["annual"])
        self.assertNotIn("缺木", res["text"])
        self.assertNotIn("杭州", json.dumps(res, ensure_ascii=False))

    def test_uncertain_time(self):
        for value, total in [("", 6), ("07:00-08:50", 8), ("07:30-09:15", 6)]:
            r = orient.reading(dict(BIRTH, time=value))
            self.assertEqual(sum(r["counts"].values()), total)
            self.assertEqual("不列时柱" in r["text"], total == 6)
        mid = orient.reading(dict(BIRTH, date="2024-02-04", time="16:27"))
        self.assertIsNone(mid["month_relation"])
        self.assertIn("交节", mid["text"])
        self.assertNotIn("月干", mid["text"])
        self.assertEqual(sum(mid["counts"].values()), 4)
        no_hour = orient.reading(dict(BIRTH, date="2024-02-04", time=""))
        self.assertEqual(no_hour["pillars"], "日柱戊戌")
        self.assertEqual(no_hour["counts"], dict(木=0, 火=0, 土=2, 金=0, 水=0))

    def test_both_calendars_and_dst(self):
        lunar = dict(BIRTH, date="2020-04-01", calendar="lunar", leap=True)
        r = orient.reading(lunar)
        self.assertEqual(r["solar_date"], "2020-05-23")
        self.assertEqual(r["pillars"], orient.reading(dict(BIRTH, date="2020-05-23"))["pillars"])
        ny = dict(BIRTH, place="纽约", tz="America/New_York")
        with self.assertRaisesRegex(ValueError, "跳时"):
            orient.reading(dict(ny, date="2024-03-10", time="02:30"))
        self.assertIn("回拨", orient.reading(dict(ny, date="2024-11-03", time="01:30"))["text"])

    def test_annual_cycle_and_topics(self):
        results = [orient.reading(BIRTH, topic, 2027) for topic in TOPICS]
        self.assertEqual(len({r["advice"] for r in results}), len(TOPICS))
        for r in results:
            self.assertEqual(r["annual"]["ganzhi"], "丁未")
            self.assertEqual(r["annual"]["relation"], "正官")
            self.assertIn("2027 立春起", r["text"])
            self.assertEqual(r["text"].count(r["advice"]), 1)
        self.assertEqual(orient.reading(BIRTH, "year", 2026)["annual"]["relation"], "七杀")
        self.assertEqual(orient.reading(BIRTH, "year", 2087)["annual"]["ganzhi"], "丁未")
        for yr in ("2027", 1899, 2101, False):
            with self.assertRaises(ValueError):
                orient.reading(BIRTH, "year", yr)

    def test_all_stems(self):
        sample = [orient.reading(dict(BIRTH, date=str(date(1990, 5, 15) + timedelta(days=i))),
                                 "general", year=2027) for i in range(10)]
        for field in ("portrait", "stem", "month_relation", "advice"):
            self.assertEqual(len({r[field] for r in sample}), 10)
        self.assertEqual(len({r["annual"]["relation"] for r in sample}), 10)

    def test_lot_range_and_repeat(self):
        self.assertEqual(orient.LOT_COUNT, 36)
        with patch.object(orient.secrets, "randbelow", return_value=35) as rng:
            last = orient.lot("work")
            self.assertEqual(last["number"], 36)
            self.assertEqual(last, orient.lot("work", 36))
            self.assertEqual(orient.lot("money", 36)["poem"], last["poem"])
            rng.assert_called_once_with(36)
        self.assertEqual(orient.lot(number=1)["title"], "听潮")
        self.assertEqual(last["title"], "回灯")

    def test_lot_collection(self):
        titles, poems, suggestions = set(), set(), set()
        for n in range(1, orient.LOT_COUNT + 1):
            readings = [orient.lot(topic, n) for topic in TOPICS]
            self.assertEqual(len({row["poem"] for row in readings}), 1)
            for row in readings:
                self.assertEqual(row["number"], n)
                self.assertEqual(len(row["title"]), 2)
                self.assertTrue(re.fullmatch(r"[一-鿿]{5}，[一-鿿]{5}。", row["poem"]))
                for key in ("title", "poem", "meaning", "advice"):
                    self.assertIn(row[key], row["text"])
                titles.add(row["title"])
                poems.add(row["poem"])
                suggestions.add(row["advice"])
                json.dumps(row)
        self.assertEqual(len(titles), orient.LOT_COUNT)
        self.assertEqual(len(poems), orient.LOT_COUNT)
        self.assertEqual(len(suggestions), orient.LOT_COUNT * len(TOPICS))

    def test_invalid_lot_or_topic(self):
        for n in (0, -1, 37, True, "2", {}, 3.5):
            with self.assertRaises(ValueError):
                orient.lot(number=n)
        for bad in ("", "career", [], None):
            with self.assertRaises(ValueError):
                orient.lot(topic=bad)
            with self.assertRaises(ValueError):
                orient.reading(BIRTH, topic=bad)


if __name__ == "__main__":
    unittest.main()
