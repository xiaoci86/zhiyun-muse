"""虚构档案。覆盖个人日运与定时一致性，测试不联网、不写私有目录。"""
from datetime import datetime, timedelta
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import east
import reading
import report
import routine
import zhiyun

MORNING = datetime.fromisoformat("2026-12-28T08:00:00+08:00")
BIRTH = dict(calendar="solar", date="1990-05-15", time="14:30", place="杭州", tz="Asia/Shanghai")
BASE = dict(mode="east", tz="Asia/Shanghai", birth=BIRTH, outfit=True)


def read(instant=MORNING, view="today", forecast=None, **patches):
    prefs = routine.prefs({}, {**BASE, **patches})
    return report.pack(instant, prefs, {}, view=view, forecast=forecast)["text"]


class EastMorning(TestCase):
    def test_basis_and_different_people(self):
        self.assertIn("庚金日主", read())
        evidence = read(view="why")
        for clue in ("日柱庚辰", "丙子日", "七杀", "年支午", "六冲", "通用黄历"):
            self.assertIn(clue, evidence)
        self.assertNotRegex(read(),"七杀|伤官|子午相冲|子辰半合")
        self.assertNotRegex(read(), "塔罗|月相|个人日|正位|逆位|1990|杭州")
        other = dict(BIRTH, date="1990-05-16")
        self.assertIn("正官", read(view="why", birth=other))
        self.assertNotEqual(read().splitlines()[2], read(birth=other).splitlines()[2])
        self.assertNotEqual(read().split("穿搭")[0], read(birth=dict(BIRTH, date="1990-06-14")).split("穿搭")[0])

    def test_ten_relations_and_day_variation(self):
        days=[MORNING + timedelta(days=i) for i in range(20)]
        result=[reading.east_day(east.reading(t.date(), BIRTH)) for t in days]
        self.assertEqual(len(set(r["relation"] for r in result)), 10)
        self.assertEqual(len(set(r["action"] for r in result)), 20)
        self.assertEqual(read(), read(MORNING+timedelta(hours=12)))
        self.assertNotEqual(read().split("穿搭")[-1], read(MORNING+timedelta(days=1)).split("穿搭")[-1])

    def test_unknown_time(self):
        unknown = dict(BIRTH,time="")
        self.assertIn("不列时柱",read(view="why",birth=unknown))
        # 次日丑与出生时支未冲。缺少出生时刻时，不参与判断。
        t = MORNING + timedelta(days=1)
        self.assertIn("时支未",read(t,view="why"))
        self.assertNotIn("时支",read(t,view="why",birth=unknown))
        self.assertIn("今日运势",read(t,birth=unknown))

    def test_wardrobe_and_context(self):
        opts=dict(scene="上午面试",items=["皮鞋","白衬衫","黑西裤","红色外套"],avoid=["红色"])
        text=read(**opts)
        for expected in ("小例子","白衬衫","黑西裤","皮鞋","注意","穿搭"):
            self.assertIn(expected,text)
        self.assertNotIn("红色",text)
        self.assertNotIn("穿搭",read(**opts,outfit=False))
        self.assertNotIn("银白",read(color=False))
        self.assertNotIn("银白",read(avoid=["白色"]))
        self.assertIn("小例子",read(short=True,**opts))
        self.assertIn("注意",read(short=True))
        self.assertNotIn("日主",read(view="outfit",**opts))
        self.assertIn("白衬衫",read(view="outfit",outfit=False,**opts))
        for f,key in [("work","事业运"),("spending","财运"),("people","感情运")]:
            self.assertTrue(read(focus=f).splitlines()[2].startswith(key))
            self.assertIn("自己做的那一步", read(focus=f,**opts))

    def test_weather_and_avoid(self):
        forecast=dict(high=8,low=3,summary="小雨",rain=90,city="苏州",date="2026-12-28",
                      checked_at="2026-12-28T00:01Z",source="虚构天气源")
        text = read(forecast=forecast,items=["高跟鞋","防水雨靴","折叠伞","白色风衣","黑长裤"],avoid=["白色"])
        for k in ("防水雨靴","折叠伞","3～8℃","虚构天气源","00:01 UTC"):
            self.assertIn(k,text)
        self.assertNotRegex(text, "白色|高跟鞋")
        self.assertNotIn("℃",read())

    @patch("west.draw",side_effect=AssertionError("不应触发西方抽牌"))
    def test_dispatch_identical_and_share_anonymous(self,_):
        state={}
        def go(cmd,arg=None,token=None):
            return zhiyun.execute(state,cmd,arg or {},MORNING,confirmed=True,token=token)
        go("save",dict(BASE,nickname="私人称呼",items=["橙色围巾"]))
        p={"at":"08:00","frequency":"daily"}
        token=go("plan",p)["binding"]
        go("bind",dict(p,binding=token))
        msg=go("dispatch",token=token)
        self.assertTrue(msg["send"])
        self.assertEqual(msg["text"],go("today")["text"])
        self.assertIn("橙色围巾",msg["text"])
        self.assertFalse(go("dispatch",token=token)["send"])
        public=go("share")["svg"]
        self.assertNotRegex(public, "私人称呼|庚金|七杀|庚辰|杭州|橙色围巾|1990|日主|个人日")
        go("forget-birth")
        self.assertNotIn("日主",go("today")["text"])
        self.assertNotIn("日柱",go("why")["text"])
