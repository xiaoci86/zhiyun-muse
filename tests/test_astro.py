"""西方盘的离线参考样例。只核对历算与交互规则，不验证占卜。"""
from datetime import timedelta
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import astro


BASE = dict(calendar="solar", date="1990-05-15", time="14:30",
            place="杭州", tz="Asia/Shanghai")
HERE = [30.27, 120.15]

# NASA/JPL Horizons 观测量 31，CENTER=500@399，地心视黄经，UT。
# 目标 ID 为 10, 301, 199, 299, 499, 599, 699, 799, 899。
_BODIES = "太阳 月亮 水星 金星 火星 木星 土星 天王星 海王星".split()
_HORIZONS = {
    2415020.5: (280.1532941, 272.4162663, 258.9977026, 306.3743725, 283.8676754, 241.135883, 267.7167387, 250.1391591, 85.2186599),
    2451545: (280.3689092, 223.323786, 271.8892699, 241.5657794, 327.9632921, 25.2530685, 40.3956366, 314.809168, 303.1930007),
    2460390.5: (0.8646333, 134.286827, 18.6735466, 341.2485261, 328.4508459, 45.0610297, 342.3283617, 50.2901594, 357.4933028),
    2488434.5: (280.3638412, 293.9453638, 298.2941861, 265.8174454, 254.0066373, 227.0073379, 216.9553344, 21.7317206, 169.5029741),
}


class AstroTests(unittest.TestCase):
    def test_ephemeris_reference(self):
        for jd, expected in _HORIZONS.items():
            pos = astro._longitudes(astro._J2000 + timedelta(days=jd - 2451545))
            self.assertEqual(list(pos), _BODIES)
            for name, target in zip(_BODIES, expected):
                with self.subTest(jd=jd, name=name):
                    diff = abs((pos[name] - target + 180) % 360 - 180)
                    self.assertLess(diff, astro._MARGIN[name])

    def test_rises_in_the_east(self):
        # 独立几何检验。J2000 真恒星时约 280.457°，将黄经转赤道系。
        # 地平高度应近 0，且随着地球自转上升，排除选中下降点。
        for lat, lon in [(0, 0), (51.48, 0), (39.9, 116.4), (-33.87, 151.21), (40.71, -74)]:
            phi = math.radians(lat)
            lam = math.radians(astro._longitudes(astro._J2000, (lat, lon))["上升"])
            e = math.radians(23.4393)
            x, y, z = math.cos(lam), math.sin(lam)*math.cos(e), math.sin(lam)*math.sin(e)

            def altitude(advance):
                st = math.radians(280.457 + lon + advance)
                projection = z*math.sin(phi) + math.cos(phi)*(x*math.cos(st) + y*math.sin(st))
                return math.degrees(math.asin(projection))

            self.assertAlmostEqual(altitude(0), 0, delta=.003)
            self.assertGreater(altitude(.25), 0)

    def test_local_time_and_houses(self):
        out = astro.reading(BASE, HERE)
        self.assertEqual([out[k] for k in ["sun", "moon", "ascendant", "number"]],
                         ["金牛座", "摩羯座", "处女座", 3])
        self.assertEqual(out["houses"]["太阳"], 9)
        self.assertEqual(out["houses"]["金星"], 8)
        # 1990 年 5 月杭州为夏令时 UTC+9。
        utc = dict(BASE, time="05:30", tz="Etc/UTC")
        self.assertEqual(astro.reading(utc, HERE)["signs"], out["signs"])
        for fragment in ("杭州", "1990-05-15", "30.27", "120.15", "14:30"):
            self.assertNotIn(fragment, json.dumps(out, ensure_ascii=False))

    def test_noon_not_assumed(self):
        for clk in ("", "未知", "03:10-05:30"):
            out = astro.reading(dict(BASE, time=clk), HERE)
            self.assertEqual(out["ascendant"], "")
            self.assertEqual(out["houses"], {})
            self.assertEqual(out["sun"], "金牛座")
        for coords, reason in [(None, "坐标"), ([71, 18], "高纬度")]:
            out = astro.reading(BASE, coords)
            self.assertEqual(out["ascendant"], "")
            self.assertIn(reason, out["note"])

    def test_change_of_sign(self):
        # 2024 年春分前后，当日不明确时刻时不能给默认星座。
        birth = dict(BASE, date="2024-03-20")
        for clock, expected in [("", ""), ("10:00-13:00", ""), ("11:06", ""),
                                ("07:00", "双鱼座"), ("17:30", "白羊座")]:
            out = astro.reading(dict(birth, time=clock), HERE)
            self.assertEqual(out["sun"], expected)
            if not expected:
                self.assertNotIn("太阳", out["signs"])
                self.assertIn("分界", out["note"])

    def test_dst_jump_and_fold(self):
        b = dict(BASE, place="纽约", tz="America/New_York")
        with self.assertRaisesRegex(ValueError, "跳时"):
            astro.reading(dict(b, date="2024-03-10", time="02:30"), [40.7, -74])
        out = astro.reading(dict(b, date="2024-11-03", time="01:30"), [40.7, -74])
        self.assertFalse(out["ascendant"])
        self.assertIn("回拨", out["note"])

    def test_lunar_normalization(self):
        lunar = dict(BASE, date="2020-04-01", calendar="lunar", leap=True)
        self.assertEqual(astro.reading(lunar, HERE),
                         astro.reading(dict(BASE, date="2020-05-23"), HERE))

    def test_number_and_topic(self):
        views = [astro.reading(BASE, HERE, t, 2027) for t in
                 ("general", "work", "money", "love", "year")]
        self.assertEqual(len({v["theme"] for v in views}), 5)
        self.assertEqual(views[-1]["personal_year"], 4)
        self.assertIn("2027", views[-1]["theme"])
        self.assertIn("水星", views[1]["theme"])
        self.assertIn("金星", views[3]["theme"])
        self.assertEqual({v["number"] for v in views}, {3})
        self.assertTrue(all(len(prompts) == 12 for prompts in astro._PROMPTS.values()))

    def test_strict_input(self):
        for coords in (["东", "西"], [True, 90], [float("nan"), 0], [91, 0], [0, -181],
                       "39,116", {"x": 0}, [0]):
            with self.assertRaisesRegex(ValueError, "坐标"):
                astro.reading(BASE, coords)
        for year in (True, 1800, 2101, None, "2027"):
            with self.assertRaisesRegex(ValueError, "年份"):
                astro.reading(BASE, topic="year", year=year)
        with self.assertRaises(ValueError):
            astro.reading(BASE, topic="unknown")


if __name__ == "__main__":
    unittest.main()
