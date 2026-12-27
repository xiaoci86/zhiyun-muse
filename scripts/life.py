"""知运的可选天气和衣柜模块。只在用户明确许可后调用 weather。

Open-Meteo 的免费托管接口限非商业用途，https://open-meteo.com/en/terms 。
每次显示预报请同时输出 source。天气图标、文章或外部图像都不在此模块内。
"""

from __future__ import annotations

import datetime as dt
import http.client
import json
import math
import re
import urllib.parse
import urllib.request


SOURCE = ("天气 [Open-Meteo](https://open-meteo.com/) · 地名 [GeoNames](https://www.geonames.org/)"
          " · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 已取整并中文摘要")
_GEO = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST = "https://api.open-meteo.com/v1/forecast"
# 中文地名在不同国家可能重名或查不到。例如「东京」在简体索引中也会返回国内村庄。
_ALIASES = {
    "东京": ("Tokyo", "JP"), "東京": ("Tokyo", "JP"), "大阪": ("Osaka", "JP"),
    "京都": ("Kyoto", "JP"), "首尔": ("Seoul", "KR"), "台北": ("Taipei", "TW"),
    "臺北": ("Taipei", "TW"), "香港": ("Hong Kong", "HK"), "澳门": ("Macao", "MO"),
    "新加坡": ("Singapore", "SG"), "曼谷": ("Bangkok", "TH"), "伦敦": ("London", "GB"),
    "巴黎": ("Paris", "FR"), "柏林": ("Berlin", "DE"), "纽约": ("New York", "US"),
    "旧金山": ("San Francisco, California", "US"), "洛杉矶": ("Los Angeles, California", "US"),
    "多伦多": ("Toronto, Ontario", "CA"), "温哥华": ("Vancouver, British Columbia", "CA"),
    "悉尼": ("Sydney, New South Wales", "AU"), "墨尔本": ("Melbourne, Victoria", "AU"),
}
# 仅传城市名及可选行政区，不允许地址、经纬度或拼接附加字段。
_CITY = re.compile(r"[^\W\d_][^\W\d_ .\-’']*(?:[ .\-’'][^\W\d_ .\-’']+){0,4}", re.UNICODE)
_CODE = {
    0: "晴", 1: "大部晴朗", 2: "局部多云", 3: "阴", 45: "雾", 48: "雾凇",
    51: "毛毛雨", 53: "毛毛雨", 55: "毛毛雨较密", 56: "冻毛毛雨", 57: "冻毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨", 66: "冻雨", 67: "冻雨",
    71: "小雪", 73: "中雪", 75: "大雪", 77: "雪粒", 80: "阵雨", 81: "阵雨",
    82: "强阵雨", 85: "阵雪", 86: "强阵雪", 95: "雷暴", 96: "雷暴伴冰雹", 99: "雷暴伴冰雹",
}


def _get(url: str, params: dict) -> dict:
    req = urllib.request.Request(
        url + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": "Zhiyun/1 personal daily weather", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=4) as response:
        return json.loads(response.read(131072))


def _location(city: str):
    parts = [x.strip() for x in city.replace("，", ",").split(",")]
    if (len(city) > 45 or len(parts) > 2 or not all(_CITY.fullmatch(x) for x in parts)
            or re.search(r"街道|小区|花园|公寓|大厦|住址|出生|生日|天气|穿搭|今天|明天|路口|出差|会议|我在|住在|身份证|电话|密码|客户", city)):
        return None
    name = parts[0].removesuffix("市")
    if len(name) < 2 or (len(parts) == 1 and name in {"朝阳", "长安", "鼓楼", "和平", "新城"}):
        return None
    cjk = bool(re.search(r"[\u3400-\u9fff]", name))
    query = {"name": ", ".join([name, *parts[1:]]), "count": 20, "language": "zh" if cjk else "en",
             "format": "json"}
    if name in _ALIASES and len(parts) == 1:
        query["name"], query["countryCode"] = _ALIASES[name]
        query["language"] = "en"
    elif len(parts) == 2 and re.fullmatch("[a-zA-Z]{2}", parts[1]):
        query["name"], query["countryCode"] = name, parts[1].upper()
    target = query["name"].split(",")[0].casefold()
    matches = []
    for p in _get(_GEO, query).get("results", []):
        if "countryCode" in query and p.get("country_code") != query["countryCode"]:
            continue
        if p.get("name", "").removesuffix("市").casefold() != target:
            continue
        kind = p.get("feature_code", "")
        # 过滤同名乡村。仍有多个同名城市时要求补行政区，避免取搜索首条。
        if kind in ("PPLC", "PPLA", "PPLA2", "PPLA3") or (kind == "PPL" and (p.get("population") or 0) >= 50000):
            matches.append(p)
    return matches[0] if len(matches) == 1 else None


def _number(n, low, high):
    return type(n) in (int, float) and math.isfinite(n) and low <= n <= high


def weather(city: str, day: dt.date, tz: str) -> dict | None:
    """返回目的地所指定日期的天气。tz 是提醒时区，旅行时不覆盖目的地时区。"""
    if not isinstance(city, str) or type(day) is not dt.date:
        return None
    try:
        city = city.strip()
        loc = _location(city)
        if not loc or not _number(loc["latitude"], -90, 90) or not _number(loc["longitude"], -180, 180):
            return None
        zone = loc["timezone"]
        if not re.fullmatch(r"[A-Za-z_+-]+(?:/[A-Za-z0-9_+-]+){1,2}", zone):
            return None
        date = day.isoformat()
        params = {
            "latitude": round(loc["latitude"], 2), "longitude": round(loc["longitude"], 2),
            "daily": "temperature_2m_min,temperature_2m_max,weather_code,precipitation_probability_max,wind_speed_10m_max",
            "timezone": zone, "start_date": date, "end_date": date,
        }
        result = _get(_FORECAST, params)
        daily = result["daily"]
        if daily["time"] != [date]:
            return None
        low, high = daily["temperature_2m_min"][0], daily["temperature_2m_max"][0]
        if not (_number(low, -100, 65) and _number(high, -100, 65) and low <= high):
            return None
        rain = daily.get("precipitation_probability_max", [None])[0]
        wind = daily.get("wind_speed_10m_max", [None])[0]
        code = daily.get("weather_code", [None])[0]
        summary = _CODE.get(code, "天气现象未知")
        if _number(wind, 0, 400) and wind >= 38:
            summary += "，风较大"
        return {
            "city": city, "date": date, "timezone": zone, "low": round(low), "high": round(high),
            "rain": round(rain) if _number(rain, 0, 100) else None,
            "wind": round(wind) if _number(wind, 0, 400) else None,
            "summary": summary, "source": SOURCE, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
            AttributeError, IndexError, OverflowError, RecursionError):
        return None


_CATEGORIES = (
    ("umbrella", r"伞"),
    ("feet", r"鞋|靴|凉拖"),
    ("small", r"帽|围巾|丝巾|方巾|手套|领带|领结|袜|项链|手链|耳钉|包|腰带|发带|发夹|墨镜"),
    ("one", r"连衣裙|长袍|连体|套装|旗袍|长裙套"),
    ("lower", r"裤|裙"),
    ("over", r"外套|西装|西服|风衣|夹克|大衣|冲锋衣|羽绒|棉服|棉袄|开衫|雨衣|马甲|皮衣|披肩"),
    ("upper", r"衫|恤|卫衣|上衣|针织|毛衣|背心|打底|吊带|短袖|长袖|polo|短T|白T|黑T"),
)
_HUES = ("蓝", "青绿", "红", "紫", "黄", "黑", "白", "灰", "棕褐咖", "橙", "粉", "银", "金")


def _hues(name: str) -> set[str]:
    return {hue for hue in _HUES if any(letter in name for letter in hue)}


def _blocked(item, exclusions):
    for x in exclusions:
        if x in item:
            return True
        if (len(x) == 1 or x.endswith("色")) and _hues(x).intersection(_hues(item)):
            return True
    return False


def _kind(item):
    for key, rx in _CATEGORIES:
        if re.search(rx, item, re.I):
            return key
    return None


def outfit(items: list[str], forecast: dict | None, scene: str, color: str,
           alt: bool = False, avoid: list[str] | None = None) -> str:
    """仅从衣柜选单品，缺件以明确的条件句补足。调用者负责临时和长期偏好的范围。"""
    scene, color = scene or "", (color or "").strip()
    exclusions = [x.strip() for x in (avoid or []) if isinstance(x, str) and x.strip()]
    if _blocked(color, exclusions):
        color = ""
    f = forecast or {}
    lo, hi = f.get("low"), f.get("high")
    known = _number(lo, -100, 65) and _number(hi, -100, 65) and lo <= hi
    label = str(f.get("summary") or "")
    # 未联网也可采纳用户在本次场景中明确描述的体感，不反推具体天气数字。
    if not known and not label:
        if re.search("下雨|有雨|阵雨|小雨|中雨|大雨|下雪", scene) and not re.search("没雨|没下雨|不下雨|没有雨|不会下雨|不下雪", scene):
            label = "雪" if "下雪" in scene else "雨"
    wet = bool(re.search("雨|雪|雷暴|冰雹", label)) or (_number(f.get("rain"), 0, 100) and f["rain"] >= 40)
    windy = "风较大" in label or (_number(f.get("wind"), 0, 400) and f["wind"] >= 38)
    chilly = (known and lo < 10) or (not known and bool(re.search("早晚凉|早晚冷|早上冷|晚上凉|很冷|降温", scene)))
    cold = known and hi <= 6
    hot = (known and hi >= 28) or (not known and bool(re.search("下午热|中午热|很热|闷热|炎热", scene)))
    variable = known and hi - lo >= 9
    formal = bool(re.search("通勤|会议|开会|面试|商务|客户|见客|上班|上台|答辩|正式|汇报", scene))
    outdoors = bool(re.search("旅行|旅游|户外|爬山|步行|跑步|登山|运动|骑行", scene))
    groups = {}
    for raw in items or []:
        if not isinstance(raw, str):
            continue
        item = raw.strip()
        if (not item or len(item) > 28 or re.search(r"[\x00-\x1f<>]|没有|不要|不穿|不带|别穿|不喜欢|不想", item)
                or _blocked(item, exclusions)):
            continue
        kind = _kind(item)
        if not kind:
            continue
        if wet and re.search("绒面|麂皮|翻毛|高跟|细跟|拖地|帆布鞋|不防水", item):
            continue
        if (hot and re.search("厚|棉袄|棉服|羽绒|羊绒|毛衣|围巾|大衣|毛线帽|保暖", item)
                or (known and lo >= 24 and kind == "over" and not re.search("薄|轻|雨衣|防晒", item))):
            continue
        if (chilly and re.search("短裤|热裤|凉鞋|凉拖|吊带|背心裙|露趾|超短裙", item)
                or cold and kind == "over" and not re.search("羽绒|保暖|厚|大衣|棉服|棉袄|羊毛", item)):
            continue
        if (formal or outdoors or wet) and re.search("拖鞋|人字拖|睡衣", item):
            continue
        if outdoors and re.search("高跟|细跟|超短裙|西装|西服|长裙", item):
            continue
        if formal and re.search("破洞|热裤|短裤|吊带|背心|运动套装", item):
            continue
        if kind == "umbrella" and (not wet or windy or "雷暴" in label):
            continue
        score = 0
        for important, pattern, weight in (
            (wet, "防滑|防水|雨衣|雨靴|伞", 8),
            (cold or chilly, "保暖|羊毛|羊绒|羽绒|厚|棉服|毛衣|围巾|大衣", 6),
            (hot, "透气|亚麻|棉麻|薄|短袖|短裤|凉鞋|防晒", 6),
            (windy, "防风|冲锋衣|风衣", 5),
            (formal, "衬衫|西装|直筒|皮鞋|风衣|乐福|西裤", 4),
            (outdoors, "运动|速干|轻便|防晒|透气|跑鞋", 4),
        ):
            if important and re.search(pattern, item):
                score += weight
        if color and (color in item or _hues(color).intersection(_hues(item))):
            score += 1
        groups.setdefault(kind, {})[item] = score

    def pick(key):
        options = groups.get(key, {})
        if not options:
            return None
        ordered = sorted(options, key=options.get, reverse=True)
        return ordered[1 if alt and len(ordered) > 1 else 0]

    pair = [x for x in (pick("upper"), pick("lower")) if x]
    if pick("one") and ((not alt and len(pair) < 2) or (alt and len(pair) >= 2) or not pair):
        pair = [pick("one")]
    clothes = [x for x in (pick("over"), *pair, pick("feet")) if x]
    extras = [x for x in (pick("small"), pick("umbrella")) if x]
    if len(clothes) + len(extras) > 4:
        extras = [extras[-1]]
    advice = []
    if clothes:
        if len(clothes) > 2:
            advice.append("、".join(clothes[:-1]) + "，再配" + clothes[-1] + "。")
        elif len(clothes) == 2:
            advice.append("配".join(clothes) + "。")
        else:
            advice.append("可以选" + clothes[0] + "。")
    if extras:
        advice.append(("带上" if clothes else "可以带上") + "和".join(extras) + "。")
    if color and any(_hues(color).intersection(_hues(item)) for item in clothes + extras):
        advice[-1] = advice[-1].rstrip("。") + "，刚好呼应今天的" + color + "配色。"
    if not clothes:
        if cold:
            options = ("保暖内搭配厚外套", "羽绒服配长裤")
        elif hot:
            options = ("透气上衣配轻薄长裤", "轻薄衬衫配宽松下装")
        elif outdoors:
            options = ("轻便长裤配运动鞋", "速干上衣配防滑鞋")
        elif formal:
            options = ("素色衬衫配直筒裤", "简洁内搭配合身外套")
        else:
            options = ("素色上衣配长裤", "简洁内搭配直筒下装")
        generic = next((x for x in (options[::-1] if alt else options) if not _blocked(x, exclusions)), "")
        if generic:
            advice.append("如果有合适的单品，试试" + generic + "。")
    if cold:
        if not pick("over") and clothes:
            advice.append("外层选厚实保暖的款式。")
    elif chilly and hot:
        advice.append("里面穿轻薄些，外层选方便穿脱的款式。")
    elif hot and not chilly:
        advice.append("尽量选轻薄透气的面料。")
    elif chilly or variable or "怕冷" in scene or "空调" in scene:
        if known and lo <= 3 and hi <= 15:
            advice.append("早晚接近冰点，出门记得加一层保暖内搭。" if lo >= -3 else "早晚气温低，外层要够保暖，里面也多加一层。")
        elif pick("over"):
            advice.append("早晚穿好外套，进屋后再按体感调整。" if chilly else "外层选方便穿脱的款式。")
        else:
            advice.append("进空调房时可以多搭一层。" if "空调" in scene else "备一件随时能穿脱的外搭。")
    if wet:
        advice.append("注意防滑，优先选防水材质。" if (pick("umbrella") or windy or "雷暴" in label)
                      else "带好雨具，注意防滑。")
    elif windy:
        advice.append("外层尽量防风。")
    if alt and clothes and all(len(group) == 1 for group in groups.values()) and not (pick("one") and pick("upper") and pick("lower")):
        if pick("over") and not chilly and not windy and not wet:
            advice.append("外层敞开穿，露出内搭。")
        elif pick("feet") and len(clothes) == 1:
            advice.append("如果有备选，换双同样好走的鞋也可以。")
        elif pick("one") and pick("one") in clothes:
            advice.append("有合适的轻便外搭，可以搭在外面。")
        elif formal:
            advice.append("换个细节，把衣角收整齐。")
        elif "衬衫" in "".join(clothes) and not chilly:
            advice.append("试着把袖口挽一折。")
        else:
            advice.append("这几件先不换，试试把内搭下摆收进腰间。")
    if color and not clothes and not extras:
        advice.append("有" + color + "配饰再点缀即可。")
    return "".join(x for x in advice if not _blocked(x, exclusions)) or "穿一身舒适、符合场合的搭配即可。"

