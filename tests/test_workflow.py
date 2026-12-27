"""生日、衣柜、天气与时间均为测试样例。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime,timedelta,timezone
from unittest import TestCase
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import east
import routine
import zhiyun

BASE=datetime.fromisoformat("2026-12-28T07:30:00+08:00")
P={"tz":"Asia/Shanghai","mode":"both"}
B={"date":"1990-05-15","calendar":"solar","place":"杭州","time":"","tz":"Asia/Shanghai"}

class Story(TestCase):
    def setUp(self):
        self.s={}
        self.tick=BASE
        self.go("save",P)

    def go(self,cmd,arg=None,token=None):
        return zhiyun.execute(self.s,cmd,arg or {},self.tick,confirmed=True,token=token)

    def tarot(self,cmd="today",arg=None):
        arg=arg or {}
        return self.go(cmd,arg|{"use":{"mode":"both"}|arg.get("use",{})})

    def bind(self,freq="daily"):
        q={"at":"07:30","frequency":freq}
        token=self.go("plan",q)["binding"]
        self.go("bind",q|{"binding":token})
        return token

    def test_preview_and_pick(self):
        session={}
        arg={"use":{"mode":"west","draw":"manual"}}
        rev=zhiyun.execute(session,"preview",arg,self.tick)
        self.assertFalse(session)
        self.assertTrue(rev["pending"])
        self.assertNotIn("正位",rev["text"])
        hand=rev["session"]
        next_one=zhiyun.execute(session,"preview",arg|{"session":hand,"pick":2},self.tick)
        self.assertEqual(next_one["card"],hand["options"][1])
        self.assertFalse(session)

    def test_unrelated_commands_never_draw(self):
        for cmd in ("why","moon","outfit","ask"):
            self.go(cmd)
        self.assertNotIn("daily",self.s)
        self.assertEqual(self.tarot("today",{"physical":["节制","正位"]})["card"],"M14:U")
        self.assertIn("本人录入",self.tarot("why")["text"])

    def test_choose_once(self):
        self.go("save",{"draw":"manual"})
        self.assertTrue(self.tarot("today")["pending"])
        options=self.s["daily"]["options"][:]
        self.tarot("today")
        self.go("save",{"reversals":False,"draw":"auto"})
        self.assertEqual(self.tarot("today",{"pick":1})["card"],options[0])
        for focus in ("work","people","spending"):
            self.assertEqual(self.tarot("today",{"use":{"focus":focus,"tone":"direct"}})["card"],options[0])
        with self.assertRaises(ValueError):
            self.tarot("today",{"pick":2})
        self.tick+=timedelta(days=1)
        self.assertTrue(self.tarot("today")["card"].endswith(":U"))

    def test_account_free_moon_and_stable_day(self):
        card=self.tarot("today")["card"]
        self.assertIsNotNone(card)
        self.go("ask")
        self.tarot("share")
        self.assertEqual(self.tarot("today")["card"],card)
        self.assertIn("近似",self.go("moon")["text"])

    def test_explicit_consent(self):
        for action in routine.__dict__.get("WRITE",zhiyun.WRITE):
            with self.assertRaises(ValueError):
                zhiyun.execute(self.s,action,{},BASE)
        with self.assertRaises(ValueError):
            self.go("today",{"use":{"history":True}})
        self.assertNotIn("topics",self.s)

    def test_private_chart_and_public_card(self):
        self.go("save",{"birth":B,"city":"上海","items":["测试私物"],"outfit":True})
        self.go("trip",{"date":"2026-12-28","use":{"scene":"保密行程"}})
        self.go("today")
        self.assertIn("日柱",self.go("why")["text"])
        svg=self.go("share")["svg"]
        ET.fromstring(svg)
        for private in ("上海","杭州","1990","保密行程","测试私物","日柱"):
            self.assertNotIn(private,svg)
        self.go("forget-birth")
        self.assertNotIn("日柱",self.go("why")["text"])
        self.assertNotIn("1990",json.dumps(self.s))
        self.assertNotIn("birth",self.s["prefs"])

    def test_share_matches(self):
        self.go("save",{"mode":"east","history":True})
        for _ in range(6):
            content=self.go("today")
            self.assertIn(content["topic"],self.go("share")["svg"])
            self.tick+=timedelta(days=1)

    @patch("life.weather",return_value=None)
    def test_travel_and_no_external_lookup(self,query):
        self.go("save",{"city":"上海","weather":True,"outfit":True})
        self.go("trip",{"date":"2026-12-28","use":{"city":"东京","weather":False}})
        self.go("trip",{"date":"2026-12-28","use":{"scene":"见客户"}})
        self.go("today")
        query.assert_not_called()
        self.tick+=timedelta(days=1)
        self.assertIn("没查到",self.go("today")["text"])
        query.assert_called_once_with("上海",self.tick.date(),P["tz"])
        self.assertNotIn("见客户",str(self.s))

    @patch("life.weather")
    def test_weather_cache(self,query):
        query.return_value=dict(city="上海",date="2026-12-28",low=7,high=12,rain=90,summary="雨",source="示例来源")
        self.go("save",{"city":"上海","weather":True,"outfit":True})
        self.go("why")
        self.go("moon")
        query.assert_not_called()
        self.assertIn("示例来源",self.go("today")["text"])
        self.tick+=timedelta(minutes=179)
        self.go("outfit")
        self.assertEqual(query.call_count,1)
        self.tick+=timedelta(minutes=1)
        query.return_value=None
        self.assertNotIn("12℃",self.go("outfit")["text"])
        self.assertEqual(query.call_count,2)
        self.go("save",{"weather":False})
        self.go("today")
        self.assertEqual(query.call_count,2)
        self.assertNotIn("forecast",self.s)

    def test_avoid(self):
        self.go("save",{"items":["蓝衬衫","红衬衫"],"avoid":["蓝色"],"mode":"east"})
        patch={"use":{"avoid":["红色"]}}
        self.assertNotIn("暖红",self.go("today",patch)["text"])
        self.assertNotIn("蓝衬衫",self.go("outfit",patch)["text"])

    def test_daily_after_edit(self):
        token=self.bind()
        self.assertFalse(self.go("dispatch",token="wrong")["send"])
        self.assertTrue(self.go("dispatch",token=token)["send"])
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.assertEqual(self.go("plan",{"at":"08:00","frequency":"daily"})["binding"],token)
        self.go("bind",{"at":"08:00","frequency":"daily","binding":token})
        self.tick+=timedelta(minutes=30)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.tick+=timedelta(days=1)
        self.assertTrue(self.go("dispatch",token=token)["send"])
        self.go("skip",{"date":"2026-12-30"})
        self.tick+=timedelta(days=1)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.assertEqual(self.go("show")["next"],"2026-12-31T08:00+08:00")
        self.tick+=timedelta(days=1)
        self.assertTrue(self.go("dispatch",token=token)["send"])
        self.assertLessEqual(len(self.s["issued"]),2)
        with self.assertRaises(ValueError):
            self.go("clear")
        self.go("pause")
        self.tick+=timedelta(days=1)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.go("clear")
        self.assertFalse(self.s)

    def test_weekdays_late_and_zone(self):
        token=self.bind("weekdays")
        self.tick+=timedelta(days=5)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.tick+=timedelta(days=2,hours=1)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        self.tick-=timedelta(minutes=61)
        self.assertFalse(self.go("dispatch",token=token)["send"])
        with self.assertRaises(ValueError):
            self.go("save",{"tz":"Asia/Tokyo"})
        self.go("pause")
        self.go("save",{"tz":"Asia/Tokyo"})
        self.assertIn("+09:00",self.go("plan",{"at":"07:30","frequency":"daily"})["next"])

    def test_spring_forward_and_fall_back(self):
        self.go("save",{"tz":"America/New_York"})
        self.tick=datetime.fromisoformat("2026-03-08T01:55:00-05:00")
        self.assertEqual(self.go("plan",{"at":"02:30","frequency":"daily"})["next"],"2026-03-09T02:30-04:00")
        self.tick=datetime.fromisoformat("2026-11-01T01:30:00-04:00")
        token="a"*16
        self.go("bind",{"at":"01:30","frequency":"daily","binding":token})
        self.assertTrue(self.go("dispatch",token=token)["send"])
        self.tick=datetime.fromisoformat("2026-11-01T01:30:00-05:00")
        self.assertFalse(self.go("dispatch",token=token)["send"])

    def test_cli_preview_and_bad_flags_leave_no_file(self):
        with tempfile.TemporaryDirectory() as folder:
            for args,expected in ((["preview"],0),(["save","--confirm","--svg"],1),(["save"],1),(["dispatch","--binding","a"*16,"--svg"],1)):
                proc=subprocess.run([sys.executable,"-B",str(ROOT/"scripts/zhiyun.py")]+args,
                                    capture_output=True,env=dict(os.environ,ZHIYUN_HOME=folder))
                self.assertEqual(proc.returncode,expected)
            self.assertFalse(list(Path(folder).iterdir()))
