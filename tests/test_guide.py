"""端到端交互与生日资料隔离，所有输入均虚构。"""
from datetime import datetime
import json
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import guide
import orient
import routine
import zhiyun
import west

T=datetime.fromisoformat("2026-12-28T08:00:00+08:00")
B=dict(date="1990-05-15",time="14:30",place="杭州市",tz="Asia/Shanghai",calendar="solar")
A=dict(birth=B,mode="both",nickname="虚构访客",tz="Asia/Shanghai")


class Flow(TestCase):
    def setUp(self):
        self.s={}

    def go(self,cmd,**kw):
        return zhiyun.execute(self.s,cmd,kw,T,confirmed=True)

    @patch("west.draw",side_effect=AssertionError("不应自动抽牌"))
    def test_welcome_does_not_draw(self,_):
        w=self.go("welcome")
        self.assertEqual(w["next"],"birth")
        self.assertEqual(w["mode"],"east")
        self.assertNotRegex(w["text"],"塔罗|西玄|合看|选流派")
        self.assertIn("出生",w["text"])
        self.assertFalse(self.s)

    def test_guest_reading_and_annual(self):
        for mode in ("east","west","both"):
            for topic in guide.TOPICS:
                data=self.go("profile",guest=True,use=dict(A,mode=mode),topic=topic,year=2027)
                self.assertEqual("east" in data,mode!="west")
                self.assertEqual("west" in data,mode!="east")
                self.assertEqual("comparison" in data,mode=="both")
                if mode!="east":
                    self.assertEqual(data["west"]["ascendant"],"处女座")
                    self.assertEqual(data["west"]["personal_year"],4)
                if mode!="west":
                    self.assertEqual(data["east"]["annual"]["ganzhi"],"丁未")
        self.assertFalse(self.s)
        for year in (False,199,1989,2101):
            with self.assertRaises(ValueError):
                self.go("profile",use=A,topic="work",year=year)

    def test_time_and_location(self):
        self.assertTrue(self.go("locate",place="杭州市")["found"])
        self.assertFalse(self.go("locate",place="火星")["found"])
        for b in (dict(B,time=""),dict(B,place="未收录城市"),dict(B,tz="Europe/London")):
            p=self.go("profile",use={"birth":b,"mode":"west"})
            self.assertFalse(p["west"]["ascendant"])
        self.assertNotIn("时柱",self.go("profile",use={"birth":dict(B,time="")})["east"]["pillars"])

    def test_private_fields_and_redaction(self):
        self.go("save",**A,coords=[30.27,120.15])
        self.assertIn("虚构访客",self.go("menu")["text"])
        self.assertNotIn("虚构访客",self.go("profile",guest=True,use={"birth":B})["text"])
        self.assertNotIn("虚构访客",self.go("preview")["text"])
        self.assertIn("个人日",self.go("today",use={"mode":"both"})["text"])
        for card in (self.go("share")["svg"],self.go("picture")["svg"]):
            self.assertNotRegex(card,r"虚构访客|杭州|1990|30\.27")
        self.go("save",birth=dict(B,place="未收录"))
        self.assertNotIn("coords",self.s["prefs"])
        self.assertFalse(self.go("profile",use={"mode":"west"})["west"]["ascendant"])
        self.go("save",coords=[30.27,120.15])
        self.go("forget-birth")
        self.assertNotRegex(json.dumps(self.s),r"coords|1990|30\.27")
        with self.assertRaises(ValueError):
            self.go("profile")
        self.go("save",nickname="")
        self.assertNotIn("nickname",self.s["prefs"])

    def test_inputs(self):
        for cfg in ({"coords":[1,2]},{"nickname":"\n"},dict(A,coords=[True,0]),dict(A,coords=[45,float('nan')])):
            with self.assertRaises(ValueError):
                self.go("save",**cfg)
        self.assertFalse(self.s)

    def test_separate_selection_replay(self):
        self.go("save",**A)
        key=self.go("today",use={"mode":"west"})["card"]
        self.assertIsNotNone(key)
        s=self.go("spread",count=3,topic="love")
        self.assertTrue(s["pending"])
        self.assertNotIn("正位",s["text"])
        session=s["session"]
        with patch("west.draw",side_effect=AssertionError("不得重抽")):
            self.assertEqual(6,len({k.split(":")[0] for k in session["options"]}))
            for picks in ([0,1,2],[1,2],[1,True,3],[6,1,6]):
                with self.assertRaises(ValueError):
                    self.go("spread",session=session,picks=picks)
            q=dict(session=session,picks=[4,1,6])
            a=self.go("spread",**q)
            self.assertEqual(a,self.go("spread",**q))
            self.assertEqual([west.interpret(session["options"][i-1])["name"] for i in q["picks"]],
                             [c["name"] for c in a["cards"]])
            self.assertEqual(key,self.go("today",use={"mode":"west"})["card"])

    def test_topic_and_cards(self):
        raw=[["太阳","正位"],["星币侍从","正位"],["月亮","逆位"]]
        lines=set()
        for t in guide.FOCUS:
            s=self.go("spread",physical=raw,topic=t)
            lines.add(s["cards"][1]["line"])
            art=self.go("picture",kind="spread",physical=raw,topic=t)["svg"]
            ET.fromstring(art)
            self.assertIn("星币侍从",art)
        self.assertEqual(len(lines),4)
        with self.assertRaises(ValueError):
            self.go("spread",physical=[raw[0],raw[0],raw[1]])
        self.assertEqual(1,len(self.go("spread",auto=True,count=1)["cards"]))

    def test_love_advice_and_card_replay(self):
        import romance
        for card in west._deck().values():
            for direction in ("正位","逆位"):
                x=self.go("spread",count=1,topic="love",physical=[[card["name"],direction]])
                self.assertEqual(x["cards"][0]["line"],romance.advice(card["name"],direction))
                self.assertTrue(x["cards"][0]["line"])
        q=self.go("spread",count=1,topic="love",physical=[["星币四","逆位"]])
        self.assertNotIn("闲置",q["text"])

    def test_lot_replay(self):
        for n in range(1,orient.LOT_COUNT+1):
            x=self.go("lot",number=n,topic="year")
            self.assertEqual(x,self.go("lot",number=n,topic="year"))
            art=self.go("picture",kind="lots",number=n)["svg"]
            ET.fromstring(art)
            self.assertIn(x["title"],art)
        with self.assertRaises(ValueError):
            self.go("picture",kind="lots")

    def test_muse_public_commands_do_not_open_store(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("routine.directory",return_value=Path(folder)):
                with patch("routine.store",side_effect=AssertionError("访客不可调取档案")):
                    with patch("sys.argv",["zhiyun","welcome"]),patch("builtins.print"):
                        self.assertEqual(0,zhiyun.main())
            self.assertEqual([],list(Path(folder).iterdir()))

    def test_offline_page_has_no_private_content(self):
        self.go("save",**A)
        html=self.go("pocket")["html"]
        self.assertNotIn("虚构访客",html)
        self.assertIn("复制给 Muse",html)
        self.assertNotRegex(html,r"fetch\(|localStorage|XMLHttpRequest|<script src|<iframe")
        self.assertIn("default-src 'none'",html)
        self.assertEqual(self.go("pocket")["html"],html)

    def test_real_install_assets(self):
        self.assertEqual(guide.picture({}).strip(),(ROOT/"examples/welcome.svg").read_text("utf8").strip())
        for key,record in guide._cities().items():
            self.assertTrue(key)
            self.assertTrue(-90<=record[0]<=90 and -180<=record[1]<=180)
            routine.east.get_zone(record[2])
