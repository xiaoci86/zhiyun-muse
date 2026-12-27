"""知运东方模块。只做历法计算及公开配色映射，不联网，不保存个人资料。"""
from __future__ import annotations

import base64
import json
import re
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

if __package__:
    from .vendor.lunar_python import Lunar, Solar
else:
    from vendor.lunar_python import Lunar, Solar


# lunar-python 给出的交节瞬间使用固定 UTC+8，不能拿有历史夏令时的
# Asia/Shanghai 代替。生日的日柱和时柱则按出生地墙上时钟计算。
_CHINA = timezone(timedelta(hours=8))
_ELEMENT = dict(zip("甲乙丙丁戊己庚辛壬癸", "木木火火土土金金水水"))
_COLOR = {"木": "青绿", "火": "暖红", "土": "黄棕", "金": "银白", "水": "蓝黑"}
_CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?")
_YMD = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@lru_cache(maxsize=1)
def _bundled_zones() -> dict:
    src = Path(__file__).resolve().parent / "vendor" / "zones.json"
    return json.loads(src.read_text(encoding="ascii"))


def get_zone(name: str) -> ZoneInfo:
    """优先读取系统时区库，系统未提供相应时区时使用随包的原始 TZif 数据。"""
    if (not isinstance(name, str) or not name or len(name) > 120
            or not re.fullmatch(r"[A-Za-z0-9_+/-]+", name)):
        raise ValueError("请填写 IANA 时区名，例如 Asia/Shanghai。")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        try:
            raw = base64.b64decode(_bundled_zones()[name], validate=True)
            return ZoneInfo.from_file(BytesIO(raw), key=name)
        except (KeyError, ValueError, OSError):
            raise ValueError("这个时区暂不可用。请核实 IANA 时区名称或补齐系统时区资料。") from None


def _birth_day(birth: dict) -> date:
    value = birth.get("date")
    if not isinstance(value, str) or not _YMD.fullmatch(value):
        raise ValueError("请按 YYYY-MM-DD 填写出生日期。")
    y, m, d = map(int, value.split("-"))
    if not 1900 <= y <= 2100:
        raise ValueError("当前支持的出生年份为 1900 至 2100 年。")
    kind = birth.get("calendar")
    leap = birth.get("leap", False)
    if not isinstance(leap, bool):
        raise ValueError("请确认是否为农历闰月。")
    if kind == "solar":
        if leap:
            raise ValueError("公历日期不能勾选农历闰月。")
        try:
            return date(y, m, d)
        except ValueError:
            raise ValueError("公历出生日期无效，请核对年月日。") from None
    if kind != "lunar":
        raise ValueError("请明确出生日期是公历 solar 还是农历 lunar。")
    if "leap" not in birth:
        raise ValueError("农历出生日期请明确是否为闰月（leap）。")
    if not 1 <= m <= 12 or not 1 <= d <= 30:
        raise ValueError("请核对农历月份和农历日。")
    try:
        solar = Lunar.fromYmd(y, -m if leap else m, d).getSolar()
        return date(solar.getYear(), solar.getMonth(), solar.getDay())
    except Exception:
        # 上游对不存在的闰月和超过月长的日号只抛出通用 Exception。
        raise ValueError("农历日期不存在，请检查闰月、大小月与日期。") from None


def _wall(day: date, clock: str, end: bool) -> datetime:
    if not _CLOCK.fullmatch(clock):
        raise ValueError("请用 HH:MM、HH:MM-HH:MM 或留空表示未知时刻。")
    t = [int(s) for s in clock.split(":")]
    if len(t) == 2:
        t.append(59 if end else 0)
    return datetime(day.year, day.month, day.day, *t)


def _range(day: date, value):
    if value in ("", None, "未知", "不知道", "unknown"):
        return _wall(day, "00:00", False), _wall(day, "23:59", True), True
    if not isinstance(value, str):
        raise ValueError("出生时间请用 HH:MM，未知时留空。")
    parts = value.split("-", 1)
    start = _wall(day, parts[0], False)
    end = _wall(day, parts[-1], True)
    if end < start:
        raise ValueError("时段跨日或顺序不明，请先确认出生日期。")
    return start, end, False


def _candidates(wall: datetime, zone: ZoneInfo) -> list[datetime]:
    # 时间拨快时，有的墙上时刻不存在；回拨时，两个瞬间可对应同一时刻。
    possible = set()
    for fold in (0, 1):
        instant = wall.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        if instant.astimezone(zone).replace(tzinfo=None) == wall:
            possible.add(instant)
    return sorted(possible)


def _boundaries(start: datetime, end: datetime, zone: ZoneInfo):
    # 未知时刻只用范围两端判断哪些年、月柱稳定，不据此给用户分配时辰。
    first, last = start, end
    while first <= end:
        low = _candidates(first, zone)
        if low:
            break
        first += timedelta(minutes=1)
    else:
        raise ValueError("该地区在这个日期或时刻发生过跳时，无法确认出生瞬间，请核对。")
    while last >= first:
        high = _candidates(last, zone)
        if high:
            return low[0], high[-1], len(low) > 1 or len(high) > 1
        last -= timedelta(minutes=1)
    raise ValueError("该时段存在时区切换，无法确认出生时间。")


def _inputs(birth: dict):
    if not isinstance(birth, dict):
        raise ValueError("请提供出生资料，或直接查看通用黄历。")
    day = _birth_day(birth)
    if not isinstance(birth.get("place"), str) or not birth["place"].strip():
        raise ValueError("个人排盘请确认出生地，填写城市即可。")
    zone = get_zone(birth.get("tz"))
    start, end, unknown = _range(day, birth.get("time"))
    lo, hi, repeated = _boundaries(start, end, zone)
    return day, start, end, unknown, lo, hi, repeated


def validate_birth(birth: dict) -> None:
    """有效时不返回任何隐私数据，失败抛出中文 ValueError。"""
    _inputs(birth)


def _local_chart(dt: datetime):
    return Solar.fromYmdHms(*dt.timetuple()[:6]).getLunar()


def _personal(birth: dict) -> dict:
    day, start, end, unknown, lo, hi, repeated = _inputs(birth)
    early, late = (_local_chart(i.astimezone(_CHINA)) for i in (lo, hi))
    local = Solar.fromYmd(day.year, day.month, day.day).getLunar()
    day_pillar = local.getDayInGanZhi()
    parts, notes = [], []
    for name, method in (("年", "getYearInGanZhiExact"), ("月", "getMonthInGanZhiExact")):
        left, right = getattr(early, method)(), getattr(late, method)()
        if left == right:
            parts.append(name + "柱" + left)
        else:
            notes.append("交节前后" + name + "柱不同，已省略")
    parts.append("日柱" + day_pillar)
    if unknown:
        notes.append("出生时间未知，不列时柱")
    elif (start.hour + 1) // 2 == (end.hour + 1) // 2:
        parts.append("时柱" + _local_chart(start).getTimeInGanZhi())
    else:
        notes.append("给出的范围跨时辰，不列时柱")
    if not unknown and end.hour == 23:
        notes.append("晚子时日柱仍按当日，子时时干沿用历法库口径")
    if repeated:
        notes.append("时钟回拨，已比对重复时段，仅列共同结果")
    notes.append("按出生地民用时，零点换日，立春分年、节令分月，不校正真太阳时")
    if birth["calendar"] == "lunar":
        notes.append("农历按中国历法换算")
    element = _ELEMENT[day_pillar[0]]
    return {
        "pillars": "、".join(parts), "element": element, "color": _COLOR[element],
        "note": "；".join(notes) + "。", "solar_date": day.isoformat(),
        "lunar_date": local.toString(),
    }


def reading(day: date, birth: dict | None = None) -> dict:
    """按用户当地公历日期查中国黄历。个人盘与通用宜忌保持分离。"""
    if not isinstance(day, date) or not 1900 <= day.year <= 2100:
        raise ValueError("黄历请使用 1900 至 2100 年间的日期。")
    lunar = Solar.fromYmd(day.year, day.month, day.day).getLunar()
    ganzhi = lunar.getDayInGanZhi()
    return {
        "yi": list(lunar.getDayYi()), "ji": list(lunar.getDayJi()),
        "lunar": lunar.toString(), "ganzhi": ganzhi, "term": lunar.getJieQi() or "",
        "color": _COLOR[_ELEMENT[ganzhi[0]]],
        "note": "按所选公历日查中国通用黄历，节气为中国历日标记。宜忌是传统原词，日色仅作穿搭灵感。",
        "personal": None if birth is None else _personal(birth),
    }
