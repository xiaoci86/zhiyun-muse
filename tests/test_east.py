"""东方计算与时间边界回归。固定样例验证实现口径，不评价民俗解读。"""
import json
import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfoNotFoundError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import east


DAY = date(2026, 12, 28)
BASE = dict(date="1990-05-15", calendar="solar", leap=False, time="14:30",
            place="杭州", tz="Asia/Shanghai")


def chart(**values):
    return east.reading(DAY, dict(BASE, **values))["personal"]


class EastTests(unittest.TestCase):
    def test_general_almanac(self):
        today = east.reading(DAY)
        self.assertEqual(today["yi"], ["造畜稠", "教牛马"])
        self.assertIn("入宅", today["ji"])
        self.assertNotIn("会亲友", today["yi"])
        self.assertIn("会亲友", east.reading(DAY + timedelta(days=1))["yi"])
        self.assertEqual(today["lunar"], "二〇二六年冬月二十")
        self.assertEqual(today["ganzhi"], "丙子")
        self.assertEqual(today["term"], "")
        self.assertEqual(today["color"], "暖红")
        self.assertIsNone(today["personal"])
        self.assertEqual(east.reading(date(2024, 2, 4))["term"], "立春")
        self.assertIn("正月初一", east.reading(date(2026, 2, 17))["lunar"])

    def test_input_unchanged_and_personal_separate(self):
        original = dict(BASE)
        data = east.reading(DAY, original)
        self.assertEqual(original, BASE)
        self.assertEqual(data["personal"]["pillars"], "年柱庚午、月柱辛巳、日柱庚辰、时柱癸未")
        self.assertEqual(data["personal"]["element"], "金")
        self.assertEqual(data["personal"]["color"], "银白")
        self.assertEqual(data["yi"], east.reading(DAY)["yi"])
        self.assertNotIn("杭州", json.dumps(data, ensure_ascii=False))

    def test_no_time_no_invented_hour(self):
        self.assertEqual(chart(time="")["pillars"], "年柱庚午、月柱辛巳、日柱庚辰")
        self.assertEqual(chart(time="07:00-08:35")["pillars"][-1], "辰")
        self.assertNotIn("时柱", chart(time="07:00-09:00")["pillars"])
        self.assertEqual(chart(date="2024-02-04", time="")["pillars"], "日柱戊戌")

    def test_leap_month_requires_explicit_flag(self):
        leap = chart(calendar="lunar", date="2020-04-01", leap=True)
        common = chart(calendar="lunar", date="2020-04-01", leap=False)
        self.assertEqual(leap["solar_date"], "2020-05-23")
        self.assertEqual(common["solar_date"], "2020-04-23")
        self.assertIn("闰四月", leap["lunar_date"])
        lunar = dict(BASE, calendar="lunar")
        del lunar["leap"]
        with self.assertRaisesRegex(ValueError, "闰月"):
            east.validate_birth(lunar)

    def test_solar_term_with_minute_precision(self):
        def at(t):
            return chart(date="2024-02-04", time=t)["pillars"]
        self.assertIn("年柱癸卯、月柱乙丑", at("16:26"))
        self.assertIn("年柱甲辰、月柱丙寅", at("16:28"))
        self.assertNotIn("月柱", at("16:27"))
        self.assertNotIn("年柱", at("16:27"))
        self.assertIn("年柱癸卯", at("16:27:06"))
        self.assertIn("年柱甲辰", at("16:27:08"))
        self.assertIn("时柱", at("16:27"))

    def test_local_day_stays_local_while_term_is_absolute(self):
        for tz, before, after in [("Asia/Tokyo", "17:26", "17:28"),
                                  ("America/New_York", "03:26", "03:28")]:
            self.assertIn("年柱癸卯", chart(tz=tz, date="2024-02-04", time=before)["pillars"])
            self.assertIn("年柱甲辰", chart(tz=tz, date="2024-02-04", time=after)["pillars"])
        self.assertIn("日柱庚辰", chart(tz="America/New_York", time="22:30")["pillars"])

    def test_late_zi_day_rule(self):
        for t in ("22:59", "23:00", "23:59"):
            self.assertIn("日柱庚辰", chart(time=t)["pillars"])
        self.assertIn("时柱戊子", chart(time="23:00")["pillars"])
        self.assertIn("晚子时", chart(time="23:59")["note"])
        self.assertIn("日柱辛巳", chart(date="1990-05-16", time="00:00")["pillars"])

    def test_dst_gaps_and_overlaps(self):
        with self.assertRaisesRegex(ValueError, "跳时"):
            chart(tz="America/New_York", date="2024-03-10", time="02:30")
        with self.assertRaisesRegex(ValueError, "跳时"):
            chart(tz="Pacific/Apia", date="2011-12-30", time="")
        repeat = chart(tz="America/New_York", date="2024-11-03", time="01:30")
        self.assertIn("回拨", repeat["note"])

    def test_bundled_zones_without_system_database(self):
        class NoSystem:
            from_file = staticmethod(east.ZoneInfo.from_file)
            def __init__(self, _key):
                raise ZoneInfoNotFoundError
        with patch.object(east, "ZoneInfo", NoSystem):
            for key in east._bundled_zones():
                self.assertEqual(east.get_zone(key).key, key)
            z = east.get_zone("Asia/Shanghai")
            self.assertEqual(datetime(1990, 7, 1, tzinfo=z).utcoffset(), timedelta(hours=9))
            self.assertEqual(datetime(2025, 7, 1, tzinfo=z).utcoffset(), timedelta(hours=8))

    def test_invalid_input(self):
        for change in [dict(date="2024-02-30"), dict(date="2024-02-01", calendar="lunar", leap=True),
                       dict(legacy="ignored", leap=True), dict(calendar="lunar", leap="no"),
                       dict(date="1801-01-01"), dict(time="23:10-00:01"), dict(time="24:00"),
                       dict(time="3点"), dict(calendar=None), dict(place=" "), dict(tz="../etc/passwd"),
                       dict(tz="Not/A_Zone"), dict(tz=None)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                east.validate_birth(dict(BASE, **change))
        self.assertIsNone(east.validate_birth(BASE))

    def test_portable_selection_and_boundaries(self):
        for d in (date(1900, 1, 1), date(2100, 12, 31)):
            self.assertTrue(east.reading(d)["ganzhi"])
        for d in (date(1899, 12, 31), date(2101, 1, 1), "2025-01-01", None):
            with self.assertRaises(ValueError):
                east.reading(d)
        self.assertEqual({east.reading(DAY + timedelta(days=i))["color"] for i in range(10)},
                         {"暖红", "黄棕", "青绿", "蓝黑", "银白"})


if __name__ == "__main__":
    unittest.main()
