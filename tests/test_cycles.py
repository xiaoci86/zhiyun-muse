"""大运、流年与临界日期。样例均为虚构，检验历算口径。"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cycles
import east


B = dict(date="1990-05-15", calendar="solar", time="14:30", place="杭州", tz="Asia/Shanghai")
NOW = datetime.fromisoformat("2026-12-28T08:00:00+08:00")


def read(birth=B, at=NOW, **kw):
    result = cycles.reading(birth, as_of=at, **kw)
    return json.loads(json.dumps(result, ensure_ascii=False))


class CycleTests(TestCase):
    def test_day_master_and_forward(self):
        info = read(gender="male")
        self.assertEqual(info, read(direction="forward"))
        self.assertEqual(info["direction"], "forward")
        self.assertEqual(info["periods"][0]["start_from"], "1997-08-10")
        self.assertEqual([p["ganzhi"] for p in info["periods"][:4]], ["壬午", "癸未", "甲申", "乙酉"])
        self.assertEqual((info["stem"],info["current"]["relation"]), ("庚", "偏财"))
        self.assertEqual(info["annual"]["relation"], "七杀")
        self.assertEqual(info["current"], info["selected"][0])
        self.assertNotIn("杭州", info["text"])
        self.assertNotIn("gender", info)
        self.assertNotIn("1990-05-15", info["text"])

    def test_backward_and_timeline(self):
        info = read(gender="female")
        self.assertEqual(info,read(direction="backward"))
        self.assertEqual(info["periods"][0]["start_from"], "1993-07-10")
        self.assertEqual([p["ganzhi"] for p in info["periods"][:4]], ["庚辰","己卯","戊寅","丁丑"])
        self.assertGreaterEqual(len(info["periods"]),8)
        for a,b in zip(info["periods"],info["periods"][1:]):
            self.assertEqual(a["end_from"],b["start_from"])
            self.assertEqual(a["end_to"],b["start_to"])

    def test_yin_year_with_previous_lichun(self):
        b = dict(B,date="2000-01-01",time="12:00")
        self.assertEqual(read(b,gender="male")["direction"],"backward")
        info = read(b,gender="female")
        self.assertEqual(info["direction"],"forward")
        # 小寒 2000-01-06 09:00:42，按分钟差 7020，折 1 年 7 月 15 天。
        self.assertEqual(info["periods"][0]["start_from"], "2001-08-16")

    def test_precycle_and_exchange_day(self):
        d = datetime.fromisoformat("1997-08-10T00:00:00+08:00")
        before = read(at=d-timedelta(seconds=1),gender="male")
        self.assertEqual(before["current"]["index"],0)
        self.assertIn("尚未起运",before["text"])
        self.assertEqual(read(at=d,gender="male")["current"]["index"],1)
        x = read(at=d.replace(year=2027),gender="male")
        self.assertEqual(x["current"]["ganzhi"], "乙酉")
        self.assertEqual(read(at=d.replace(year=2027).astimezone(timezone.utc),gender="male"),x)
        edges = read(year=2027, gender="male")
        self.assertEqual([p["ganzhi"] for p in edges["selected"]], ["甲申","乙酉"])
        self.assertIn("2027-08-10",edges["text"])
        self.assertEqual(edges["current"]["ganzhi"],"甲申")

    def test_spring_boundary_by_second(self):
        boundary = datetime.fromisoformat("2024-02-04T08:27:07+00:00")
        self.assertEqual(read(at=boundary-timedelta(seconds=1))["annual"]["ganzhi"],"癸卯")
        self.assertEqual(read(at=boundary)["annual"]["ganzhi"],"甲辰")
        b = dict(B,date="2024-02-04",time="16:27")
        info = read(b,gender="female")
        self.assertEqual(info["need"],"time")
        self.assertEqual(info["periods"],[])
        self.assertIsNone(info["direction"])
        self.assertEqual(read(dict(b,time="16:27:06"),gender="female")["direction"], "forward")
        self.assertEqual(read(dict(b,time="16:27:07"),gender="female")["direction"], "backward")

    def test_unknown_time(self):
        b = dict(B,time="")
        info = read(b,gender="male")
        self.assertLess(info["periods"][0]["start_from"], "1997-08-10")
        self.assertGreater(info["periods"][0]["start_to"], "1997-08-10")
        self.assertEqual(info["current"]["ganzhi"], "甲申")
        x = read(b,datetime.fromisoformat("2027-08-10T08:00:00+08:00"),gender="male")
        self.assertIsNone(x["current"])
        self.assertEqual(x["need"],"time")
        self.assertEqual([p["ganzhi"] for p in x["selected"]], ["甲申","乙酉"])

    def test_dst_and_overseas(self):
        b = dict(B,date="2018-11-04",time="01:30",place="纽约",tz="America/New_York")
        info = read(b,gender="male")
        self.assertIn("回拨",info["text"])
        self.assertLess(info["periods"][0]["start_from"],info["periods"][0]["start_to"])
        with self.assertRaises(ValueError):
            read(dict(b,date="2018-03-11",time="02:30"),gender="male")
        # 杭州当年夏令时 14:30，相当于新加坡 13:30。
        sg = dict(B,time="13:30",place="新加坡",tz="Asia/Singapore")
        self.assertEqual(read(sg,gender="male")["periods"],read(gender="male")["periods"])
        self.assertNotEqual(read(dict(sg,time="14:30"),gender="male")["periods"],
                            read(gender="male")["periods"])

    def test_lunar_and_civil_birth_same_day(self):
        l = east.Solar.fromYmd(1990,5,15).getLunar()
        b = dict(B,calendar="lunar",date=f"{l.getYear():04d}-{abs(l.getMonth()):02d}-{l.getDay():02d}",
                 leap=l.getMonth()<0)
        self.assertEqual(read(b,gender="female"),read(gender="female"))

    def test_missing_rule_still_shows_year(self):
        x = read(year=2027,topic="work")
        self.assertEqual(x["need"],"direction")
        self.assertIsNone(x["current"])
        self.assertEqual(x["periods"],[])
        self.assertEqual(x["annual"]["ganzhi"],"丁未")
        self.assertIn("事业",x["text"])
        self.assertIn("财运",read(topic="money")["text"])
        self.assertIn("感情",read(topic="love")["text"])

    def test_invalid_input(self):
        for kw in (dict(year=True),dict(year=1800),dict(year=1980),dict(gender=""),
                   dict(gender="male",direction="forward"),dict(direction="auto"),dict(topic="other")):
            with self.assertRaises(ValueError):
                read(**kw)
        with self.assertRaises(ValueError):
            read(at=NOW.replace(tzinfo=None))
        with self.assertRaises(ValueError):
            read(at=NOW.replace(year=1988))

    def test_edge_years(self):
        b = dict(B,date="1900-01-01",time="12:00")
        ans = read(b,year=2100,gender="female")
        self.assertGreater(ans["selected"][0]["index"],18)
        x = read(dict(B,date="2100-12-31"),year=2100,gender="male")
        self.assertIsNone(x["current"])
        self.assertEqual(x["selected"][0]["index"],0)
