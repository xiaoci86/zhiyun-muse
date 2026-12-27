"""天气、衣柜与日签的离线回归。不触发联网或读取用户资料。"""
import datetime as dt
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import life
import poster


DAY = dt.date(2026, 12, 28)
CITY = dict(name="Tokyo", country_code="JP", feature_code="PPLC",
            latitude=35.67648, longitude=139.65032, timezone="Asia/Tokyo")
DAILY = dict(time=[DAY.isoformat()], temperature_2m_min=[3.2], temperature_2m_max=[9.6],
             weather_code=[61], wind_speed_10m_max=[39], precipitation_probability_max=[68])


def sample(**changes):
    with patch.object(life, "_get", side_effect=[{"results": [CITY]}, {"daily": dict(DAILY, **changes)}]) as get:
        return life.weather("东京", DAY, "Asia/Shanghai"), get.call_args_list


class WeatherTests(unittest.TestCase):
    def test_minimal_public_fields(self):
        weather, calls = sample()
        self.assertEqual((weather["city"], weather["date"], weather["low"], weather["high"],
                          weather["rain"]), ("东京", "2026-12-28", 3, 10, 68))
        self.assertIn("雨", weather["summary"])
        self.assertIn("风较大", weather["summary"])
        for s in ("Open-Meteo", "GeoNames", "CC BY 4.0", "取整"):
            self.assertIn(s, weather["source"])
        query, forecast = [c.args[1] for c in calls]
        self.assertEqual(set(query), {"name", "count", "language", "format", "countryCode"})
        self.assertEqual((query["name"], query["countryCode"]), ("Tokyo", "JP"))
        self.assertEqual(set(forecast), {"latitude", "longitude", "timezone", "daily", "start_date", "end_date"})
        self.assertEqual(forecast["timezone"], "Asia/Tokyo")
        self.assertEqual(forecast["latitude"], 35.68)

    def test_no_address_or_itinerary(self):
        with patch.object(life, "_get") as get:
            for text in ("", "朝阳", "上海，明天出差", "杭州西湖区12号", "成都&name=张", "东区街道", "深圳\n面试"):
                self.assertIsNone(life.weather(text, DAY, "Asia/Shanghai"))
            get.assert_not_called()

    def test_ambiguous_or_wrong_place(self):
        for rows in ([], [CITY, CITY], [dict(CITY, country_code="CN")],
                     [dict(CITY, feature_code="ADM1")], [dict(CITY, latitude=-900)]):
            with patch.object(life, "_get", return_value={"results": rows}) as get:
                self.assertIsNone(life.weather("东京", DAY, "Asia/Tokyo"))
                self.assertEqual(get.call_count, 1)

    def test_bad_weather_data(self):
        for fields in ({"time": ["2026-12-27"]}, {"temperature_2m_min": [11]},
                       {"temperature_2m_max": [float("nan")]}, {"temperature_2m_max": []},
                       {"temperature_2m_min": [None]}):
            self.assertIsNone(sample(**fields)[0])

    def test_no_fake_rain_probability(self):
        self.assertIsNone(sample(precipitation_probability_max=[None])[0]["rain"])
        self.assertIsNone(sample(precipitation_probability_max=[125])[0]["rain"])

    def test_network_failure(self):
        for error in (TimeoutError(), ValueError("bad payload"), ConnectionError()):
            with patch.object(life, "_get", side_effect=error):
                self.assertIsNone(life.weather("上海市", DAY, "Asia/Shanghai"))


class OutfitTests(unittest.TestCase):
    def test_rain_before_color(self):
        result = life.outfit(["麂皮蓝鞋", "防滑短靴", "折叠伞"], dict(low=15, high=20, rain=80), "", "蓝")
        self.assertIn("防滑短靴", result)
        self.assertIn("折叠伞", result)
        self.assertNotIn("麂皮", result)
        alternate = life.outfit(["运动鞋", "高跟鞋"], dict(rain=90), "", "", alt=True)
        self.assertNotIn("高跟鞋", alternate)

    def test_high_wind_and_snow(self):
        s = life.outfit(["短裤", "凉鞋", "羽绒服", "伞"], dict(low=-9, high=0, summary="大雪", wind=52), "", "")
        self.assertIn("羽绒服", s)
        self.assertIn("防滑", s)
        for item in ("短裤", "凉鞋", "伞"):
            self.assertNotIn(item, s)

    def test_cold_morning_shanghai(self):
        text = life.outfit(["米色风衣","黑裤子","藏蓝伞"],dict(low=-1,high=9,summary="局部多云",rain=0),"","")
        self.assertIn("保暖",text)
        self.assertNotIn("热了",text)
        self.assertNotIn("伞",text)

    def test_hot_workday(self):
        s = life.outfit(["毛衣", "亚麻衬衫", "短裤", "西装裤"], dict(low=26, high=34), "开会", "红色")
        self.assertIn("西装裤", s)
        self.assertIn("亚麻衬衫", s)
        self.assertNotIn("短裤", s)
        self.assertNotIn("毛衣", s)

    def test_outdoors(self):
        s = life.outfit(["高跟鞋", "运动鞋", "西装"], None, "户外", "")
        self.assertIn("运动鞋", s)
        self.assertNotIn("高跟", s)
        self.assertNotIn("西装", s)

    def test_avoid_items_and_color(self):
        s = life.outfit(["红蓝衬衫", "白衬衫", "黑色裤子", "运动鞋"], None, "面试", "红色",
                        avoid=["红色", "裤子"])
        self.assertIn("白衬衫", s)
        self.assertNotIn("红", s)
        self.assertNotIn("裤", s)

    def test_empty_wardrobe(self):
        s = life.outfit([], None, "", "米白")
        self.assertIn("如果有", s)
        self.assertNotIn("天气", s)
        self.assertNotIn("雨", s)

    def test_explicit_weather_without_network(self):
        s = life.outfit(["轻薄衬衫", "厚大衣", "伞"], None, "早晚凉，下午热，有雨", "")
        self.assertIn("轻薄衬衫", s)
        self.assertIn("穿脱", s)
        self.assertIn("伞", s)
        self.assertNotIn("厚大衣", s)
        self.assertNotIn("℃", s)
        self.assertNotIn("伞", life.outfit(["伞"], None, "今天不会下雨", ""))

    def test_alternative_with_one_coat(self):
        args = (["米色风衣", "黑裤子"], None, "", "")
        self.assertIn("敞开", life.outfit(*args, alt=True))
        self.assertNotEqual(life.outfit(*args), life.outfit(*args, alt=True))

    def test_alternative_and_known_accessory(self):
        args = (["白衬衫", "蓝色上衣", "橙色围巾"], None, "面试", "白")
        a, b = life.outfit(*args), life.outfit(*args, alt=True)
        self.assertNotEqual(a, b)
        self.assertIn("白衬衫", a)
        self.assertIn("蓝色上衣", b)
        self.assertIn("橙色围巾", life.outfit(["橙色围巾"], None, "", ""))


class PosterTests(unittest.TestCase):
    def test_readable_standalone(self):
        raw = poster.svg("节制 · 正位", "给今天留一点从容。", "藏蓝", "2026.12.28")
        doc = ET.fromstring(raw)
        self.assertEqual((doc.get("width"), doc.get("height")), ("1080", "1440"))
        self.assertIn("今日色 · 藏蓝", raw)
        self.assertIn("给今天留一点从容。", raw)
        self.assertNotIn("href", raw)
        self.assertNotEqual(raw, poster.svg("节制 · 正位", "给今天留一点从容。", "橙", "2026.12.28"))

    def test_escape_and_wrap(self):
        raw = poster.svg("<script>&", "静" * 180, "</text>", "日期\x00\u202e")
        doc = ET.fromstring(raw)
        self.assertNotIn("<script>", raw)
        self.assertNotIn("\u202e", raw)
        self.assertIn("…", raw)
        self.assertEqual(len([e for e in doc.iter() if e.get("font-size") == "45"]), 4)

    def test_optional_fields(self):
        raw = poster.svg("留白", "听听风声。", "")
        ET.fromstring(raw)
        self.assertNotIn("今日色", raw)
        self.assertIn("民俗与娱乐参考", raw)


if __name__ == "__main__":
    unittest.main()
