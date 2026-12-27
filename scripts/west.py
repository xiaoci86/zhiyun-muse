"""知运日牌与近似月相，无网络、无第三方依赖。

抽牌只生成编号；上层先保存编号，重读时仅调用 interpret。
日签内容用于娱乐、生活反思。示例 M14:U = 节制正位，S08:R = 宝剑八逆位。
"""
from datetime import datetime, timezone
from functools import lru_cache
import json
from math import atan2, cos, degrees, radians, sin, sqrt
from pathlib import Path
from random import SystemRandom

_IDS = tuple([f"M{i:02}" for i in range(22)] +
             [f"{s}{i:02}" for s in "WCSP" for i in range(1, 15)])
_FIELDS = ("meaning", "action", "caution", "work", "people", "spending")
_DIR = {"U": "正位", "R": "逆位"}
_RANDOM = SystemRandom()


@lru_cache(maxsize=1)
def _deck():
    """牌组用永久 ID 寻址，读取失败时原样报错，不编造解读。"""
    cards = json.loads(Path(__file__).with_name("tarot.json").read_text(encoding="utf-8"))
    if not isinstance(cards, dict) or set(cards) != set(_IDS):
        raise ValueError("牌库缺损，请检查知运安装文件。")
    seen = set()
    for key, card in cards.items():
        if not isinstance(card, dict) or not isinstance(card.get("name"), str):
            raise ValueError(f"牌名缺损：{key}")
        if not card["name"].strip() or card["name"] in seen:
            raise ValueError(f"重复或空牌名：{key}")
        seen.add(card["name"])
        for face in _DIR:
            data = card.get(face)
            if not isinstance(data, dict) or not all(
                    isinstance(data.get(f), str) and data[f].strip() for f in _FIELDS):
                raise ValueError(f"牌义缺损：{key}:{face}")
    return cards


def draw(count=1, reversals=True):
    """无放回抽取 count 张牌。关闭逆位时只返回正位。"""
    if type(count) is not int or not 1 <= count <= len(_IDS):
        raise ValueError("抽牌数量应为 1 至 78 的整数。")
    if not isinstance(reversals, bool):
        raise ValueError("是否启用逆位必须是布尔值。")
    _deck()
    return [key + (":R" if reversals and _RANDOM.getrandbits(1) else ":U")
            for key in _RANDOM.sample(_IDS, count)]


def interpret(token):
    """按稳定编号重读同一张牌，返回独立字典。"""
    if not isinstance(token, str):
        raise ValueError("请输入含正逆位的有效牌号。")
    key, _, face = token.partition(":")
    if key not in _IDS or face not in _DIR:
        raise ValueError("无法识别牌号或方向，请核对原记录。")
    card = _deck()[key]
    return {"name": card["name"], "direction": _DIR[face], **card[face]}


def token_for(name, direction):
    """录入实体牌需明确给出牌名和方向。"""
    if not isinstance(name, str) or direction not in ("正位", "逆位"):
        raise ValueError("请同时给出牌名和方向（正位或逆位）。")
    name = name.strip().replace("钱币", "星币").replace("金币", "星币")
    name = {"吊人": "倒吊人", "女祭师": "女祭司", "女祭祀": "女祭司",
            "愚人": "愚者", "教宗": "教皇", "恋爱": "恋人",
            "皇后": "女皇", "正义女神": "正义", "塔": "高塔"}.get(name, name)
    if name.endswith(("首牌", "王牌")):
        name = name[:-2] + "一"
    for key, card in _deck().items():
        if card["name"] == name:
            return key + (":R" if direction == "逆位" else ":U")
    raise ValueError("该牌名不在伟特 78 张牌中，请核对中文名称。")


# 简化轨道要素与主要月球黄经摄动参考 Paul Schlyter 的数值表。
# https://www.stjarnhimlen.se/comp/ppcomp.html (sections 3–9).
# 独立实现，只用于日常八分相展示，不提供天象事件的精确发生时间。
_EPOCH = datetime(1999, 12, 31, tzinfo=timezone.utc)
_PHASES = ("新月", "娥眉月", "上弦月", "盈凸月", "满月", "亏凸月", "下弦月", "残月")


def _anomaly(mean, eccentricity):
    """从平近点角求真近点角，所有角用弧度。"""
    eccentric = mean
    for _ in range(5):
        eccentric -= (eccentric - eccentricity * sin(eccentric) - mean) / (
            1 - eccentricity * cos(eccentric))
    return atan2(sqrt(1 - eccentricity**2) * sin(eccentric),
                 cos(eccentric) - eccentricity)


def moon(when):
    """按给定时刻估算地心月、日黄经差，归到最接近的八分相。"""
    if not isinstance(when, datetime) or when.utcoffset() is None:
        raise ValueError("月相需要带时区的日期和时间。")
    utc = when.astimezone(timezone.utc)
    if not 1900 <= utc.year <= 2100:
        raise ValueError("月相估算仅支持 1900 至 2100 年。")
    d = (utc - _EPOCH).total_seconds() / 86400
    solar_m = radians((356.047 + 0.9856002585 * d) % 360)
    solar_w = radians(282.9404 + 0.0000470935 * d)
    solar_lon = solar_w + _anomaly(solar_m, 0.016709 - 1.151e-9 * d)
    node = radians((125.1228 - 0.0529538083 * d) % 360)
    lunar_m = radians((115.3654 + 13.0649929509 * d) % 360)
    lunar_w = radians((318.0634 + 0.1643573223 * d) % 360)
    arg = lunar_w + _anomaly(lunar_m, 0.0549)
    lunar_lon = node + atan2(sin(arg) * cos(radians(5.1454)), cos(arg))
    f = lunar_m + lunar_w
    elong = f + node - solar_m - solar_w
    perturbations = (
        (-1.274, lunar_m - 2*elong), (0.658, 2*elong), (-0.186, solar_m),
        (-0.059, 2*lunar_m - 2*elong), (-0.057, lunar_m - 2*elong + solar_m),
        (0.053, lunar_m + 2*elong), (0.046, 2*elong - solar_m),
        (0.041, lunar_m - solar_m), (-0.035, elong), (-0.031, lunar_m + solar_m),
        (-0.015, 2*f - 2*elong), (0.011, lunar_m - 4*elong),
    )
    angle = (degrees(lunar_lon - solar_lon) +
             sum(scale * sin(a) for scale, a in perturbations)) % 360
    phase = _PHASES[int((angle + 22.5) // 45) % 8]
    return {"name": phase, "longitude_difference": round(angle, 3) % 360,
            "note": "按指定时刻估算的八分月相，接近分界时可能相差一档。"}
