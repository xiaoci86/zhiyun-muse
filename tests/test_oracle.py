"""个人日签，运行 python -B -m unittest discover -s tests -p test_oracle.py。"""
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import east
import oracle


DAY = date(2026, 12, 28)
BIRTH = dict(date="1990-05-15", calendar="solar", place="杭州",
             time="14:30", tz="Asia/Shanghai")


def card(day, pillars="日柱庚辰"):
    return oracle.read({"ganzhi": day, "personal": {"pillars": pillars}})


class OracleTests(unittest.TestCase):
    def test_actual_calendar(self):
        cal = east.reading(DAY, BIRTH)
        original = deepcopy(cal)
        result = oracle.read(cal)
        self.assertEqual(result, oracle.read(cal))
        self.assertEqual(cal, original)
        self.assertEqual(result["relation"], "七杀")
        self.assertEqual(result["element"], "火")
        self.assertEqual("庚金日主", result["master"])
        self.assertIn("子午相冲", result["why"])
        self.assertIn("和本命年支午为六冲", result["why"])
        self.assertIn("子中藏癸，对应你的伤官", result["why"])
        self.assertIn("子辰半合", result["why"])
        for field in ("date", "place", "time", "tz"):
            self.assertNotIn(BIRTH[field], str(result))
        later = oracle.read(east.reading(DAY + timedelta(days=10), BIRTH))
        self.assertEqual(result["relation"], later["relation"])
        for field in ("lead","money","work","love"):
            self.assertNotEqual(result[field], later[field])

    def test_incomplete_pillars(self):
        cal = east.reading(DAY, dict(BIRTH, date="2024-02-04", time=""))
        self.assertEqual(cal["personal"]["pillars"], "日柱戊戌")
        result = oracle.read(cal)
        self.assertIn("月柱未定", result["why"])
        for missing in ("年支", "月支", "时支"):
            self.assertNotIn(missing, str(result))

    def test_wealth(self):
        for day, prefix in (("甲子","甲为偏财"), ("乙丑","乙为正财"),
                            ("丙寅","寅中藏甲，对应你的偏财"), ("庚辰","辰中藏乙，对应你的正财")):
            self.assertIn(prefix,card(day)["why"])
        self.assertIn("流日干支不见财星", card("丙子")["why"])

    def test_month_and_palace(self):
        self.assertIn("月支逢冲", card("丙子","月柱甲午、日柱庚辰")["why"])
        self.assertIn("月支逢合", card("丙子","月柱乙丑、日柱庚辰")["why"])
        self.assertIn("子午相冲", card("丙子","日柱庚午")["why"])
        self.assertIn("子丑相合", card("丙子","日柱乙丑")["why"])
        self.assertIn("子水生寅木", card("丙子","日柱甲寅")["why"])
        self.assertIn("本命时支午", card("丙子","日柱庚辰、时柱壬午")["why"])

    def test_advice_changes_with_pillar_and_next_day(self):
        full = east.reading(DAY,BIRTH)["personal"]["pillars"]
        first = card("丙子",full)
        second = card("丁丑",full)
        self.assertIn("伤官生财",first["why"])
        self.assertIn("先谈好报酬",first["money"])
        self.assertIn("年支午为六冲",first["why"])
        self.assertIn("时支未为六冲",second["why"])
        self.assertIn("家人",first["caution"])
        self.assertIn("晚上",second["caution"])
        self.assertNotEqual(first["caution"],card("戊子",full)["caution"])
        cycle = oracle.U.JIA_ZI
        for pillars in (full,"日柱庚辰","日柱壬子","年柱丙辰、月柱庚寅、日柱己亥"):
            today = card(cycle[-1],pillars)
            for day in cycle:
                yesterday, today = today, card(day,pillars)
                for key in ("money","work","love","caution"):
                    self.assertNotEqual(yesterday[key],today[key], (day,pillars,key))

    def test_caution_by_position(self):
        for day in ("丙子","戊子"):
            # 冲、合、同支、半合分别落在年、月、日、时支。
            for pillar in ("甲午","乙丑","丙子","戊辰"):
                results = set()
                for position in "年月日时":
                    base = "" if position == "日" else "日柱甲寅、"
                    caution = card(day,base+position+"柱"+pillar)["caution"]
                    self.assertTrue(10 <= len(caution) <= 22)
                    results.add(caution)
                self.assertEqual(len(results),4)

    def test_bad_inputs(self):
        for cal in (None, {}, {"personal": None}, {"personal": {}}):
            with self.assertRaises(ValueError):
                oracle.read(cal)
        for day, pillars in (("丙丑","日柱庚辰"), ("丙子","年柱庚辰"),
                             ("丙子","日柱甲午、日柱乙丑"), ("丙子","日柱甲丑")):
            with self.assertRaises(ValueError):
                card(day, pillars)

    def test_card_limits_over_full_cycles(self):
        bounds = {"title":(4,4), "lead":(8,20), "money":(14,30),
                  "work":(14,30), "love":(14,30), "caution":(10,22),
                  "yi":(3,12), "ji":(3,12), "element":(1,1), "relation":(2,2)}
        cycle = oracle.U.JIA_ZI
        self.assertEqual(len(cycle), 60)
        for i, natal in enumerate(cycle):
            for j, day in enumerate(cycle):
                result = card(day, "月柱" + cycle[(i*7+j*2)%60] + "、日柱" + natal)
                self.assertTrue(all(isinstance(x, str) and x for x in result.values()))
                for field, (lo, hi) in bounds.items():
                    value = result[field]
                    self.assertTrue(lo <= len(value) <= hi, (field, value))
                for field in ("yi", "ji"):
                    pair = result[field].split("、")
                    self.assertEqual(len(pair), 2)
                    self.assertNotEqual(pair[0], pair[1])
                self.assertIn(day, result["why"])
                self.assertIn(result["relation"], result["why"])
                self.assertIn(natal[0],result["master"])
                for key in ("money","work","love"):
                    self.assertNotRegex(result[key],"[「」？]|点单|不吃葱|不吃辣|半合|六合|相冲|月支|临日")
                    self.assertFalse(any(star in result[key] for star in oracle._THEME))
                    first,second,last=result[key].split("。")
                    self.assertTrue(4<=len(first)<=15 and 4<=len(second)<=17)
                    self.assertEqual(last,"")

    def test_every_sentence_including_rare_combinations(self):
        for group in (oracle._MONEY,oracle._WORK,oracle._LOVE):
            for choices in group.values():
                for pair in choices:
                    summary,action,tail=pair.split("。")
                    self.assertTrue(4<=len(summary)<=15 and 4<=len(action)<=17,(summary,action))
                    self.assertNotRegex(pair,r"[？「」]|点单|不吃葱|不吃辣|一定会|必定")
                    self.assertEqual(tail,"")


if __name__ == "__main__":
    unittest.main()
