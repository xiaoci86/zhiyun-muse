"""V1.1 中文首次使用、升级档案和按需唤起的回归，全部为虚构资料。"""
from datetime import datetime
from pathlib import Path
import sys
import unittest
import tempfile
import subprocess
import os
import json
import xml.etree.ElementTree as ET
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import zhiyun
import natal

B = {"date":"1990-05-15","time":"14:30","place":"杭州","calendar":"solar"}
T = datetime.fromisoformat("2026-12-28T08:00:00+08:00")
CONFIG = {"at":"08:00","frequency":"daily"}


class MainRoute(unittest.TestCase):
    def setUp(self):
        self.state={}
        self.now=T

    def run_cmd(self,cmd,token=None,**arg):
        return zhiyun.execute(self.state,cmd,arg,self.now,confirmed=True,token=token)

    def save(self,**prefs):
        self.run_cmd("save",birth=dict(B,tz="Asia/Shanghai"),tz="Asia/Shanghai",**prefs)

    def test_only_missing_fields(self):
        self.assertNotRegex(self.run_cmd("welcome")["text"],"性别|星盘|塔罗|西玄")
        self.assertEqual(self.run_cmd("intake",birth={"date":B["date"]})["need"],["calendar","place","time"])
        for args,key in (({"calendar":"lunar"},"leap"),({"place":"未匹配城市"},"tz"),
                         ({"place":"乌鲁木齐"},"tz")):
            self.assertEqual(self.run_cmd("intake",birth=B|args)["need"],[key])
        partial=self.run_cmd("intake",birth=dict(B,time=""))
        self.assertIn("时柱 待定",partial["text"])
        self.assertNotIn("时柱",partial["east"]["pillars"])
        self.assertEqual(partial["birth"]["tz"],"Asia/Shanghai")
        with self.assertRaises(ValueError):
            self.run_cmd("intake",birth=B|{"gender":"female"})
        self.assertEqual(self.state,{})

    def test_full_partial_and_private_diagram(self):
        for time in ("14:30","","14:00-18:00"):
            entry=self.run_cmd("intake",birth=dict(B,time=time),nickname="测试昵称")
            self.assertIn("庚金",entry["text"])
            self.assertIn("月令",entry["text"])
            self.assertEqual(entry["next"],"review")
            art=self.run_cmd("portrait",guest=True,use={"birth":entry["birth"]})["svg"]
            ET.fromstring(art)
            self.assertIn("庚",art)
            self.assertNotRegex(art,"杭州|1990|测试昵称|14:30")
        self.assertFalse(self.state)

    def test_menu_only_on_request(self):
        self.save(mode="both",draw="manual",moon=True)
        with patch("west.draw",side_effect=AssertionError("意外发牌")):
            for cmd in ("profile","today","why"):
                self.assertNotRegex(self.run_cmd(cmd)["text"],"星座|上升|星盘|西玄|塔罗|月相|个人日|选牌|手抽|牌阵")
            self.assertNotIn("daily",self.state)
            self.assertRegex(self.run_cmd("menu")["text"],"西方星盘.*塔罗牌")
        s=self.run_cmd("profile",use={"mode":"west"})
        self.assertEqual(s["west"]["sun"],"金牛座")
        cards=self.run_cmd("spread",count=3)
        self.assertTrue(cards["pending"])
        self.assertNotIn("west",self.run_cmd("profile"))

    def test_legacy_profile_and_trip_cannot_switch_morning(self):
        for mode in ("west","both"):
            self.state={}
            self.save(mode=mode,draw="manual")
            self.run_cmd("trip",date="2026-12-28",use={"mode":"both","items":["绿色围巾"]})
            orig=self.run_cmd("today",use={"mode":"west"},physical=["太阳","逆位"])
            plan=self.run_cmd("plan",**CONFIG)
            self.assertTrue(plan["personalized"] and plan["outfit"] and plan["mode"]=="east")
            self.run_cmd("bind",**CONFIG,binding=plan["binding"])
            msg=self.run_cmd("dispatch",token=plan["binding"])
            self.assertEqual(msg["text"],self.run_cmd("today")["text"])
            self.assertIn("注意",msg["text"])
            self.assertNotRegex(msg["text"],"逆位|塔罗|星盘|选牌|个人日")
            self.assertEqual(orig["card"],self.run_cmd("today",use={"mode":"west"})["card"])
            self.assertFalse(self.run_cmd("dispatch",token=plan["binding"])["send"])

    def test_specific_topics_and_timelines(self):
        self.save(direction="forward")
        for code in natal.MATTERS:
            result=self.run_cmd("consult",matter=code,year=2027)
            self.assertEqual(result["annual"]["ganzhi"],"丁未")
            self.assertIn("乙酉",result["timing"])
            self.assertEqual(len(result["periods"]),2)
            self.assertTrue(result["evidence"]["hidden"])
        self.assertNotIn("matter",str(self.state))
        self.assertEqual(self.run_cmd("cycles")["current"]["ganzhi"],"甲申")
        self.assertEqual(self.run_cmd("cycles",gender="female")["direction"],"backward")
        self.assertNotIn("female",str(self.state))
        self.assertEqual(self.run_cmd("cycles")["direction"],"forward")
        self.run_cmd("save",birth=dict(B,tz="Asia/Shanghai",time=""))
        self.assertEqual(self.run_cmd("cycles")["need"],"direction")
        self.assertNotIn("direction",self.state["prefs"])

    def test_annual_does_not_require_direction(self):
        self.save()
        self.now=datetime.fromisoformat("2027-01-02T12:00:00+08:00")
        annual=self.run_cmd("cycles",scope="annual")
        self.assertIsNone(annual["need"])
        self.assertEqual(annual["annual"]["year"],2026)
        self.assertNotRegex(annual["text"],"男命|女命|性别|顺排|逆排")
        self.assertEqual(self.run_cmd("profile",topic="year")["east"]["annual"]["year"],2026)
        self.assertEqual(self.run_cmd("cycles",year=2027,scope="annual")["annual"]["year"],2027)

    def test_forget_clears_direction_and_private_history(self):
        self.save(direction="backward",history=True)
        self.run_cmd("today")
        self.run_cmd("forget-birth")
        self.assertFalse(set(self.state["prefs"])&{"birth","direction","coords"})
        self.assertNotIn("topics",self.state)
        self.assertNotIn("日主",self.run_cmd("today")["text"])
        with self.assertRaises(ValueError):
            self.run_cmd("cycles")
        with self.assertRaises(ValueError):
            self.run_cmd("save",direction="forward")

    def test_question_cli_guest_never_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            env=dict(os.environ,ZHIYUN_HOME=folder)
            def request(cmd,arg):
                res=subprocess.run([sys.executable,"-B",str(ROOT/"scripts/zhiyun.py"),cmd,"--json"],
                    env=env,encoding="utf8",input=json.dumps(arg),capture_output=True,check=True)
                return json.loads(res.stdout)
            b=request("intake",{"birth":B})["birth"]
            arg={"guest":True,"use":{"birth":b}}
            self.assertIn("庚",request("portrait",arg)["svg"])
            self.assertIn("换工作",request("consult",dict(arg,matter="job"))["text"])
            self.assertEqual(request("cycles",dict(arg,direction="forward"))["periods"][0]["ganzhi"],"壬午")
            self.assertFalse(list(Path(folder).iterdir()))
