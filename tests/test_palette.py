"""取色、私聊图短句、衣柜与气象的离线组合测试。"""
from datetime import date, timedelta
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import east
import palette
import routine


DAY = date(2026, 12, 28)
BIRTH = dict(calendar="solar", date="1990-05-15", time="14:30", place="杭州", tz="Asia/Shanghai")
CAL = east.reading(DAY, BIRTH)


def sample(day=DAY, cal=CAL, forecast=None, alt=False, **options):
    return palette.match(day, cal, routine.prefs({}, options), forecast, alt)


class TestPalette(TestCase):
    def test_natal_and_date(self):
        a = sample()
        self.assertIn("庚金日主遇丙子日", a["why"])
        self.assertIn("火生土、土生金", a["why"])
        self.assertIn(a["color"], {x[0] for x in palette._SWATCHES["土"]})
        self.assertEqual(sample(), a)
        self.assertNotEqual(sample(alt=True)["look"], a["look"])
        tomorrow = DAY + timedelta(days=1)
        self.assertNotEqual(sample(tomorrow, east.reading(tomorrow, BIRTH))["color"], a["color"])
        another = east.reading(DAY, dict(BIRTH, date="1990-05-19"))
        self.assertNotEqual(sample(cal=another)["color"], a["color"])
        plain = sample(cal=east.reading(DAY, None))
        self.assertNotIn("日主", plain["why"])
        self.assertIn("丙子日", plain["why"])

    def test_all_element_pairs(self):
        for natal in "木火土金水":
            for stem, flow in east._ELEMENT.items():
                target, _ = palette._tone(dict(personal=dict(element=natal), ganzhi=stem + "子"))
                if natal == flow:
                    self.assertEqual(target, natal)
                else:
                    self.assertIn(({natal, flow}, target), [
                        (set(pair), tone) for pair, tone in zip(
                            ("木火", "火土", "土金", "金水", "水木", "木土", "火金", "土水", "金木", "水火"),
                            "火土金水木火土金水木")])

    def test_switches_and_exclusions(self):
        for p in (sample(color=False), sample(avoid=list("红橙黄绿青蓝紫棕黑白灰粉银米驼"))):
            self.assertTrue(p["outfit"])
            for key in ("color", "hex", "accent", "accent_hex", "why"):
                self.assertEqual(p[key], "")
        p = sample(outfit=False)
        self.assertFalse(p["outfit"] or p["look"])
        self.assertTrue(p["color"] and p["accent"])
        p = sample(avoid=["棕色", "米色", "驼色", "黄色", "白色"])
        self.assertNotRegex(p["color"] + p["accent"] + p["look"], "棕|米|驼|黄|白")
        self.assertIn("避色", p["why"])
        first = sample()["color"]
        self.assertNotEqual(sample(avoid=[first + "色"])["color"], first)

    def test_private_items(self):
        for clothing in (["白衬衫", "黑西裤", "皮鞋"], ["橙色围巾"]):
            p = sample(items=clothing + ["红色大衣"], avoid=["红色"], city="杭州",
                       nickname="小章", scene="上午九点去面试")
            for item in clothing:
                self.assertIn(item, p["outfit"])
                self.assertNotIn(item, p["look"])
            self.assertNotIn("红色", p["outfit"])
            self.assertNotRegex(p["look"], "杭州|小章|九点|面试|庚金|庚辰|1990")
            self.assertIn(p["look"], p["outfit"])

    def test_forecast(self):
        p = sample(forecast=dict(low=3, high=8, summary="小雨"),
                   items=["高跟鞋", "防水雨靴", "折叠伞", "白色风衣", "黑长裤"], avoid=["白色"])
        self.assertIn("防水雨靴", p["outfit"])
        self.assertIn("折叠伞", p["outfit"])
        self.assertNotRegex(p["outfit"], "高跟鞋|白色")
        self.assertNotRegex(sample()["outfit"], "气温|℃|温差|会下雨|怕冷")
        for n in range(12):
            d = DAY + timedelta(days=n)
            cold = sample(day=d, forecast=dict(low=-10, high=-3))
            hot = sample(day=d, forecast=dict(low=26, high=32))
            self.assertRegex(cold["look"], "厚大衣|羽绒服")
            self.assertNotRegex(hot["look"], "外套|毛衣|围巾|厚|羽绒")

    def test_card_contract(self):
        seen = set()
        for n in range(60):
            d = DAY + timedelta(days=n)
            cal = east.reading(d, BIRTH)
            for forecast, scene in [(None, ""), (None, "上班"), (None, "运动"), (None, "很冷"),
                                    (None, "早晚凉"), (None, "很热"), (None, "小雨")]:
                for enabled in (False, True):
                    p = sample(d, cal, forecast, scene=scene, color=enabled)
                    self.assertIn(len(p["look"]), range(18, 37), p)
                    self.assertIn(p["look"], p["outfit"])
                    if enabled:
                        for name, code in [("color", "hex"), ("accent", "accent_hex")]:
                            self.assertRegex(p[name], r"^[\u4e00-\u9fff]{2,4}$")
                            self.assertRegex(p[code], "^#[0-9A-F]{6}$")
                            self.assertIn(p[name], p["look"])
                        self.assertNotEqual(p["color"], p["accent"])
                        if not scene:
                            seen.add(p["look"])
        self.assertGreater(len(seen), 25)
