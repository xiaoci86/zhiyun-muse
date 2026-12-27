"""独立测试个人日签、文字回退与私有附件轮换。全部使用虚构档案。"""
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dayprint
import east
import oracle
import zhiyun


MORNING = datetime.fromisoformat("2026-12-28T08:00:00+08:00")
BIRTH = dict(calendar="solar", date="1990-05-15", time="14:30", place="杭州", tz="Asia/Shanghai")
PREFS = dict(birth=BIRTH, nickname="真实昵称", items=["私藏围巾"], tz="Asia/Shanghai")


def read(day=MORNING, **prefs):
    return zhiyun.execute({}, "preview", {"use":PREFS | prefs}, day, with_card=True)


def extract(source):
    root=ElementTree.fromstring(source)
    assert root.attrib["width"]=="1080"
    return "".join(root.itertext())


def bound(**prefs):
    state={}
    zhiyun.execute(state, "save", PREFS|prefs, MORNING, confirmed=True)
    job={"at":"08:00","frequency":"daily","binding":"123456789abcdeff"}
    zhiyun.execute(state, "bind", job, MORNING, confirmed=True)
    return state,job["binding"]


class DayImage(unittest.TestCase):
    def test_same_reading_and_privacy(self):
        m=read(scene="去私人的俱乐部面试")
        self.assertIn("私藏围巾",m["text"])
        words=extract(m["svg"])
        self.assertNotRegex(words, "杭州|1990|14:30|真实昵称|私藏|俱乐部|塔罗|星座|庚辰")
        self.assertNotRegex(m["svg"].lower(),r"(<script|<foreignobject|<image|href=|url\(http|onload=)")
        for k in ["庚金日主","丙子日","财运","事业运","感情运","宜","忌","注意","幸运色","穿搭"]:
            self.assertIn(k,words)
            self.assertIn(k,m["text"])
        self.assertIn("私藏围巾",m["caption"])
        self.assertIn("小例子",m["caption"])

    def test_different_people_and_dates(self):
        a=extract(read()["svg"])
        b=extract(read(birth=dict(BIRTH,date="1990-05-16"))["svg"])
        self.assertIn("辛金日主",b)
        self.assertIn("丙子日",b)
        self.assertNotEqual(a,b)
        self.assertEqual(a,extract(read(MORNING+timedelta(hours=12))["svg"]))
        next_day=extract(read(MORNING+timedelta(days=1))["svg"])
        self.assertIn("丁丑日",next_day)
        self.assertNotEqual(a,next_day)

    def test_two_months_agree(self):
        for delta in range(60):
            t=MORNING+timedelta(days=delta)
            m=read(t)
            words=extract(m["svg"])
            f=oracle.read(east.reading(t.date(),BIRTH))
            for name in ("title","lead","money","work","love","caution"):
                self.assertIn(f[name],m["text"])
                self.assertIn(f[name],words)
            for name in ("yi","ji"):
                for term in f[name].split("、"):
                    self.assertIn(term,words)

    def test_plain_image_and_short_mode_match(self):
        # 该虚构档案过去会拿点单时的饮食偏好来暗示感情运。
        b=dict(BIRTH,date="1990-05-24")
        regular=read(birth=b)
        words=extract(regular["svg"])
        self.assertIn("感情有望升温。可以主动表达好感。",words)
        for opt in (dict(short=True),dict(tone="direct")):
            result=read(birth=b, **opt)
            for version in (result["text"],extract(result["svg"])):
                self.assertIn("感情有望升温。",version)
                self.assertNotIn("可以主动表达好感",version)
                self.assertNotRegex(version,"点单|不吃葱|不吃辣|七杀|子丑相合")
        for focus,first in [("people","感情运"),("work","事业运"),("spending","财运")]:
            result=read(focus=focus)
            self.assertNotIn("提醒 ·",result["caption"])
            for version in (result["text"],extract(result["svg"])):
                self.assertEqual(min(("财运","事业运","感情运"),key=version.index),first)
                self.assertNotRegex(version,"七杀|伤官|子辰半合")

    def test_switches(self):
        self.assertNotIn("幸运色",extract(read(color=False)["svg"]))
        self.assertNotIn("穿搭",extract(read(outfit=False)["svg"]))
        self.assertNotIn("穿搭",extract(read(outfit=False,color=False)["svg"]))
        self.assertIn("幸运色",extract(read(outfit=False)["svg"]))
        for opts in ({"birth":None},{"mode":"west"},{"day_card":False}):
            with self.assertRaises(ValueError):
                read(**opts)
        for opts in ({"day_card":False},{"birth":None}):
            state,key=bound(**opts)
            m=zhiyun.execute(state,"dispatch",{},MORNING,token=key)
            self.assertTrue(m["send"] and m["text"])
            self.assertNotIn("svg",m)
            self.assertNotIn("attachment",m)

    def test_render_failure_returns_one_complete_text(self):
        state,key=bound()
        with patch.object(dayprint,"svg",side_effect=ValueError):
            m=zhiyun.execute(state,"dispatch",{},MORNING,token=key)
        self.assertEqual(m["text"],read()["text"])
        self.assertNotIn("svg",m)
        self.assertFalse(zhiyun.execute(state,"dispatch",{},MORNING,token=key)["send"])

    def test_directory_error_keeps_fallback(self):
        state,key=bound()
        m=zhiyun.execute(state,"dispatch",{},MORNING,token=key)
        with tempfile.TemporaryDirectory() as directory:
            zhiyun._attach(state,Path(directory)/"missing",m)
        self.assertTrue(m["send"])
        self.assertNotIn("svg",m)
        self.assertNotIn("attachment",m)
        self.assertIn("庚金",m["text"])

    def test_rotation_preserves_user_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            state,key=bound()
            paths=[]
            for i in range(3):
                m=zhiyun.execute(state,"dispatch",{},MORNING+timedelta(days=i),token=key)
                zhiyun._attach(state,root,m)
                path=Path(m["attachment"])
                self.assertTrue(path.exists())
                if i==1:
                    path.write_text("用户已编辑",encoding="utf8")
                paths.append(path)
            self.assertFalse(paths[0].exists())
            self.assertEqual(paths[1].read_text("utf8"),"用户已编辑")
            self.assertIn("戊寅日",extract(paths[2].read_text("utf8")))
            zhiyun._retire(root,dict(state["rendered"],file="../"+paths[2].name))
            self.assertTrue(paths[2].exists())


if __name__=="__main__":
    unittest.main()
