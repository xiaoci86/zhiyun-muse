"""大运、流年与交运日期窗口。按节令推排，结果只用于文化体验。"""
from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta
from functools import lru_cache

if __package__:
    from . import east
    from .vendor.lunar_python.util import LunarUtil
else:
    import east
    from vendor.lunar_python.util import LunarUtil


# 按十神取一个观察角度。问事不把术语当作会发生的事件。
_FOCUS = {
    "比肩": ("同伴", "谁能和你一起走一段，又各自保留自己的节奏？"),
    "劫财": ("边界", "哪一部分是你自愿承担的，哪一部分只是不好意思拒绝？"),
    "食神": ("积累", "哪件事即使暂时没人看见，你也愿意反复练习？"),
    "伤官": ("表达", "如果只能改动一处，你会具体指出哪里、怎么改？"),
    "偏财": ("新机会", "临时多出来的选项，能不能先小范围试一次？"),
    "正财": ("稳定", "目前能重复做到的事，哪一件最值得长期维护？"),
    "七杀": ("取舍", "时间突然变紧时，有哪件事可以先放下？"),
    "正官": ("约定", "谁来决定这件事算完成，彼此的标准一样吗？"),
    "偏印": ("新视角", "平常的办法走不通时，谁会给你另一种解释？"),
    "正印": ("支持", "有哪件事，你其实可以请一个熟悉的人帮忙？"),
}
_ACTION = {
    "work": ("事业", "把最近的一次合作拆开看，先弄清谁负责最后一步。",
             "先挑一个能在一周内看到反馈的任务，拿实际结果再谈下一步。"),
    "money": ("财运", "回顾一笔人情开销，想想当时有没有说清谁付哪一份。",
              "对照最近一个月的收支，分清已经发生的和还在预期里的。"),
    "love": ("感情", "找一个双方都方便的时间，各说一件最希望被对方理解的事。",
             "回想最近一次约会，哪件小事你愿意再一起做一遍？"),
}


def _relation(stem, gz):
    return LunarUtil.SHI_SHEN[stem + gz[0]]


@lru_cache(maxsize=220)
def _spring(year):
    """取指定公历年的立春瞬间，随包历法的输出为固定 UTC+8。"""
    solar = east.Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()["立春"]
    return datetime.fromisoformat(solar.toYmdHms()).replace(tzinfo=east._CHINA)


def _annual(year, zone, stem):
    start, end = (_spring(n).astimezone(zone) for n in (year, year + 1))
    gz = east.Solar.fromYmd(year, 6, 1).getLunar().getYearInGanZhiExact()
    rel = _relation(stem, gz)
    return dict(year=year, ganzhi=gz, relation=rel, theme=_FOCUS[rel][0],
                start=start.isoformat(), end=end.isoformat())


def _shift(year, month, day):
    return date(year, month, min(day, monthrange(year, month)[1]))


def _plus_years(d, n):
    return _shift(d.year + n, d.month, d.day)


def _start_date(wall, years, months, days, hours):
    # 与 Solar.nextYear、nextMonth、next、nextHour 的顺序一致。
    # 节间隔按绝对时间算，岁月日加回出生地民用日期，月底按实际月长收尾。
    base = _plus_years(wall.date(), years)
    carry, m = divmod(base.month - 1 + months, 12)
    return _shift(base.year + carry, m + 1, base.day) + timedelta(days=days+(wall.hour+hours)//24)


def _window(lo, hi, zone, chart, yun):
    """精确到一分钟时直接取库值。范围跨多个分钟时枚举，避免月末插值偏差。"""
    wall = lo.astimezone(zone)
    a, b = (t.astimezone(east._CHINA).replace(second=0, microsecond=0) for t in (lo, hi))
    if a == b:
        start = _start_date(wall, yun.getStartYear(), yun.getStartMonth(),
                            yun.getStartDay(), yun.getStartHour())
        return start, start
    node = chart.getNextJie() if yun.isForward() else chart.getPrevJie()
    instant = datetime.fromisoformat(node.getSolar().toYmdHms()).replace(
        second=0, microsecond=0, tzinfo=east._CHINA)
    # 跨回拨时枚举整个可能的绝对时间区间，宁可给出较宽窗口。
    result = []
    while a <= b:
        minutes = abs(int((instant-a).total_seconds())) // 60
        years, rem = divmod(minutes, 4320)
        months, rem = divmod(rem, 360)
        days, rem = divmod(rem, 12)
        result.append(_start_date(a.astimezone(zone), years, months, days, rem*2))
        a += timedelta(minutes=1)
    return min(result), max(result)


def _date_span(left, right):
    return left if left == right else f"{left} 至 {right}"


def _periods(yun, first, last, stem, n):
    periods = []
    for step in yun.getDaYun(n + 1)[1:]:
        i = step.getIndex()
        gz = step.getGanZhi()
        rel = _relation(stem, gz)
        periods.append(dict(index=i, ganzhi=gz, relation=rel, theme=_FOCUS[rel][0],
                            start_from=str(_plus_years(first, (i-1)*10)),
                            start_to=str(_plus_years(last, (i-1)*10)),
                            end_from=str(_plus_years(first, i*10)),
                            end_to=str(_plus_years(last, i*10))))
    return periods


def _describe(period):
    if not period["index"]:
        return "尚未起运"
    return f"第 {period['index']} 步 {period['ganzhi']}运，运干为{period['relation']}，取象「{period['theme']}」"


def _selection(all_steps, start, end):
    # 以公历日为界，左闭右开。跨交接窗口时保留两个候选。
    return [p for p in all_steps if p["start_from"] <= end and p["end_to"] > start
            and p["end_to"] > p["start_from"]]


def reading(birth, *, as_of, gender=None, direction=None, year=None, topic="general", annual_only=False):
    """只算本次，不存出生资料、性别或问事原文。年指该年立春至次年立春。"""
    if not isinstance(as_of, datetime) or as_of.utcoffset() is None:
        raise ValueError("请提供带时区的查询时刻。")
    if gender is not None and direction is not None:
        raise ValueError("性别规则与直接指定顺逆，请只选一种。")
    if gender not in (None, "male", "female") or direction not in (None, "forward", "backward"):
        raise ValueError("请确认顺排、逆排，或选传统男命、女命口径。")
    if topic not in ("general", "work", "money", "love", "year"):
        raise ValueError("可看大运、事业、财运、感情或流年。")
    if year is not None and (type(year) is not int or not 1900 <= year <= 2100):
        raise ValueError("查询年份请用 1900 至 2100 的整数。")
    day, _, _, unknown, lo, hi, repeated = east._inputs(birth)
    zone = east.get_zone(birth["tz"])
    now = as_of.astimezone(zone)
    if not 1900 <= now.year <= 2100:
        raise ValueError("大运查询目前支持公历 1900 至 2100 年。")
    y = year if year is not None else now.year - (now < _spring(now.year).astimezone(zone))
    if (year is None and as_of < lo) or _spring(y+1) <= lo:
        raise ValueError("所查时间早于出生时间，请核对。")
    stem = east.Solar.fromYmd(day.year,day.month,day.day).getLunar().getDayInGanZhi()[0]
    annual = _annual(y, zone, stem)
    early, late = (east._local_chart(t.astimezone(east._CHINA)) for t in (lo, hi))
    ans = dict(need=None, direction=None, current=None, selected=[], periods=[],
               annual=annual, stem=stem, topic=topic)
    lines = [f"{y} 立春至次年立春 · {annual['ganzhi']}年",
             f"日主{stem}，流年天干为{annual['relation']}，借它聊聊{annual['theme']}。"]
    if annual_only:
        pass
    elif early.getMonthInGanZhiExact() != late.getMonthInGanZhiExact():
        ans["need"] = "time"
        lines.append("出生范围跨交节，月柱可能不同，先不排大运。可以确认在交节之前还是之后吗？")
    elif gender is None and direction is None:
        ans["need"] = "direction"
        lines.append("排大运还需确认顺逆。可直接指定顺排或逆排，也可选传统男命、女命口径。只看流年不用补充。")
    else:
        yang = early.getYearGanIndexExact() % 2 == 0
        # 明确指定顺逆时只适配库接口，不反推或返回用户性别。
        rule = (gender == "male") if gender else (yang == (direction == "forward"))
        yun = early.getEightChar().getYun(int(rule), 2)
        forward = yun.isForward()
        ans["direction"] = "forward" if forward else "backward"
        first, last = _window(lo, hi, zone, early, yun)
        n = max(8, (max(now.year, y+1) - first.year)//10 + 3)
        rows = _periods(yun, first, last, stem, n)
        ans["periods"] = rows
        initial = dict(index=0,ganzhi="",relation="",theme="起运前",start_from=str(day),
                       start_to=str(day),end_from=str(first),end_to=str(last))
        steps = [initial] + rows
        today = now.date().isoformat()
        present = _selection(steps,today,today)
        if len(present) == 1 and as_of >= lo:
            ans["current"] = present[0]
        if year is None:
            selected = present
            when = "现在"
        else:
            start = datetime.fromisoformat(annual["start"]).date()
            end = (datetime.fromisoformat(annual["end"])-timedelta(microseconds=1)).date()
            selected = _selection(steps,str(start),str(end))
            when = f"{y} 立春年内"
        ans["selected"] = selected
        note = "顺排" if forward else "逆排"
        window = _date_span(str(first),str(last))
        if lo.replace(second=0,microsecond=0)==hi.replace(second=0,microsecond=0):
            ans["start_age"] = dict(years=yun.getStartYear(), months=yun.getStartMonth(),
                                    days=yun.getStartDay(), hours=yun.getStartHour())
            age = "".join(f"{value}{unit}" for value,unit in zip(
                ans["start_age"].values(),("年","个月","天","小时")) if value)
            start_info = f"出生后约{age}起运，" if age else "出生当日起运，"
        else:
            start_info = "起运日期约为 "
        lines.append(f"月柱{early.getMonthInGanZhiExact()}，{note}。{start_info}{window}。")
        if unknown or repeated or first != last:
            cause = "时辰未知" if unknown else "当地时钟回拨" if repeated else "时段有跨度"
            lines.append(f"{cause}，交运日期只能估算。")
        if len(selected) == 1:
            current = selected[0]
            lines.append(f"{when} · {_describe(current)}。")
            if current["index"] > 0:
                nxt = rows[current["index"]]
                boundary = _date_span(nxt["start_from"], nxt["start_to"])
                lines.append(f"下步{nxt['ganzhi']}运，预计在 {boundary} 交接。")
            else:
                lines.append(f"第一步为{rows[0]['ganzhi']}运。")
        elif len(selected) == 2:
            left, right = selected
            boundary = _date_span(right["start_from"], right["start_to"])
            if first != last:
                ans["need"] = "time"
                prefix = "交运窗口"
            else:
                prefix = "交运日"
            lines.append(f"{when}涉及两段。{_describe(left)} → {_describe(right)}。{prefix}约为 {boundary}。")
        else:
            lines.append("无法确定所问时点的大运。")
    if len(ans["selected"])==1 and ans["selected"][0]["index"]:
        phase=ans["selected"][0]
        if phase["relation"]==annual["relation"]:
            lines.append(f"运干和年干都指向「{phase['theme']}」，可以围绕同一件事复盘。")
        else:
            lines.append(f"放在一起看，这十年的「{phase['theme']}」是背景，这一年的「{annual['theme']}」是切入点。")
    rel = annual["relation"]
    if topic in _ACTION:
        label, a, b = _ACTION[topic]
        lines.append(f"{label} · "+(a if rel in ("比肩", "劫财", "正官", "七杀") else b))
    else:
        lines.append(_FOCUS[rel][1])
    lines.append("以立春分年，仅作民俗参考。" if annual_only else "以出生地民用日期表示，交运日计新运。仅作民俗参考。")
    ans["text"] = "\n".join(lines)
    return ans
