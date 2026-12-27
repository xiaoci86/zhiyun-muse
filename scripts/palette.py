"""知运的五行取色与穿搭。所有颜色、选择规则均为产品设计，非喜用神判断。"""
import re

if __package__:
    from . import east, life
else:
    import east, life


_CYCLE = "木火土金水"
# 每组深浅交错。额外的色系标签用于过滤「米色」「卡其色」等同类偏好。
_SWATCHES = {
    "木": (("松针绿", "#305D50", ""), ("柳芽绿", "#B4C99F", ""),
          ("孔雀青", "#226773", "蓝"), ("竹青", "#93B7A3", ""),
          ("苔绿", "#697244", ""), ("豆绿", "#CBD8B6", "")),
    "火": (("朱砂红", "#B24433", ""), ("杏粉", "#EEC0AD", ""),
          ("枣红", "#843B44", ""), ("桃花粉", "#E6A9B4", ""),
          ("柿橙", "#CA642C", "橘"), ("浅藕紫", "#CEB9D1", "")),
    "土": (("栗棕", "#754630", "咖啡"), ("燕麦米", "#E0CFB0", "卡其黄"),
          ("赭黄", "#B68232", "金"), ("浅驼", "#CCAF8A", "棕卡其米"),
          ("可可棕", "#674E45", "咖啡"), ("杏黄", "#ECC97F", "")),
    "金": (("铁灰", "#565D64", ""), ("月白", "#E4EBEC", "白"),
          ("铅灰", "#626875", ""), ("银白", "#D9DFE1", ""),
          ("石墨灰", "#4B4B50", ""), ("珍珠白", "#F3EFE5", "米")),
    "水": (("藏蓝", "#213956", ""), ("雾蓝", "#AEC8D9", ""),
          ("墨黑", "#232732", ""), ("晴空蓝", "#A3CFE8", ""),
          ("靛蓝", "#334D83", ""), ("冰蓝", "#D1E5F1", "")),
}


def _tone(cal):
    """同气取本色，相生取受生一方，相克取能把两者连成相生顺序的中间色。"""
    gz = cal["ganzhi"]
    flow = east._ELEMENT[gz[0]]
    p = cal.get("personal") or {}
    natal = p.get("element")
    if not natal:
        return flow, f"{gz}日，日干{gz[0]}属{flow}，取{flow}系配色"
    pillar = re.search(r"日柱([甲乙丙丁戊己庚辛壬癸])", p.get("pillars", ""))
    name = (pillar[1] if pillar else "") + natal
    prefix = f"{name}日主遇{gz}日，"
    a, b = _CYCLE.index(natal), _CYCLE.index(flow)
    if a == b:
        return flow, prefix + f"两干同属{flow}，取{flow}系配色"
    if (b - a) % 5 > 2:
        a, b = b, a
    first, last = _CYCLE[a], _CYCLE[b]
    if (b - a) % 5 == 1:
        return last, prefix + f"{first}生{last}，取{last}系配色"
    mid = _CYCLE[(a + 1) % 5]
    return mid, prefix + f"{first}生{mid}、{mid}生{last}，取中间的{mid}系配色"


# 第二色尽量从容易找到的裤装、外搭中选。高饱和或少见色留在小件上。
_BASE = ("燕麦米", "石墨灰", "藏蓝", "珍珠白", "墨黑", "浅驼", "铁灰", "月白", "铅灰", "靛蓝", "银白")
_EASY = set(_BASE) | {"可可棕", "栗棕", "雾蓝", "松针绿", "枣红"}


def _colors(cal, seed, avoid):
    target, why = _tone(cal)
    index = _CYCLE.index(target)
    options = []
    avoid = [x.removesuffix("色") or x for x in avoid]
    # 避开整个主色系时，优先试相生邻色。
    for offset in (0, -1, 1, -2, 2):
        element = _CYCLE[(index + offset) % 5]
        group = _SWATCHES[element]
        for i in range(len(group)):
            slot = (seed + i) % len(group)
            name, code, tags = group[slot]
            if not life._blocked(name + tags + ("浅淡" if slot % 2 else "深暗"), avoid):
                options.append((element, name, code, slot % 2))
    if not options:
        return {}
    elem, name, code, light = options.pop(0)
    if elem != target:
        why += f"，依照避色偏好改用{elem}系的{name}"
    else:
        why += f"，今天选{name}"
    basics = [v for v in options if v[1] in _BASE]
    pairs = [v for v in basics if v[3] != light] or basics or options
    pair = pairs[(seed // 2) % len(pairs)] if pairs else None
    return dict(color=name, hex=code, why=why + "。", accent=pair[1] if pair else "",
                accent_hex=pair[2] if pair else "")


# 图卡句子只包含内置词和色名。绝不拼入用户的衣柜、日程或生日。
_LOOKS = {
    "cold": ("{c}高领毛衣配{a}羽绒服，领口露出一圈针织边。",
             "{c}保暖内搭叠穿{a}厚大衣，下身配加绒直筒裤。"),
    "active": ("{c}速干上衣配{a}束脚裤，鞋底选防滑纹深一些的。",
               "{c}运动上衣搭{a}工装裤，鞋带收好方便走动。"),
    "hot": ("{c}棉麻衬衫配{a}薄长裤，上衣宽松一点更透气。",
            "{c}短袖衬衫配{a}阔腿裤，挑轻薄透气的面料。"),
    "wet": ("{c}防水外套搭{a}直筒裤，裤脚收在鞋面以上。",
            "{c}衬衫搭{a}直筒裤，裤脚别盖过鞋面以免沾水。"),
    "formal": ("{c}衬衫配{a}西裤，衬衫下摆可以塞进裤子里。",
               "{c}细针织衫配{a}直筒裤，鞋和包选同一色系。",
               "{c}立领衬衫配{a}西裤，把袖扣系好更显精神。"),
    "chilly": ("{c}针织开衫搭{a}打底衫，外搭选方便穿脱的款式。",
               "{c}圆领毛衣叠穿{a}衬衫，领尖刚好露在外面。"),
    "daily": ("{c}牛津纺衬衫搭{a}直筒裤，衬衫下摆可以塞进裤子里。",
              "{c}圆领针织衫配{a}休闲裤，手表露在袖口外面。",
              "{c}针织衫搭{a}直筒裤，包可以选和上衣相近的颜色。",
              "{c}翻领上衣配{a}斜纹裤，裤脚刚好碰到鞋面。",
              "{c}开衫配{a}圆领衫，下身可以穿直筒牛仔裤。",
              "{c}短夹克配{a}工装裤，内搭选没有图案的款式。",
              "{c}套头衫搭{a}束脚裤，上衣别选太长的款式。"),
}
_POINT = {
    "cold": ("{a}厚大衣配针织衫，用{c}围巾提亮领口。",
             "{a}羽绒服叠穿毛衣，出门戴一顶{c}针织帽。"),
    "active": ("{a}运动裤搭速干上衣，背一个{c}轻便腰包。",
               "{a}运动上衣配束脚裤，用{c}帽子做点缀。"),
    "hot": ("{a}短袖衬衫配薄长裤，用{c}表带添一点颜色。",
            "{a}棉麻上衣配宽松长裤，拎一只{c}帆布包。"),
    "wet": ("{a}防水外套配直筒裤，包带挂一枚{c}小挂件。",
            "{a}长裤搭防水外套，用{c}背包点缀全身。"),
    "formal": ("{a}衬衫配直筒西裤，手腕上用{c}表带点缀。",
               "{a}直筒裤搭纯色衬衫，{c}留给随身小包。"),
    "chilly": ("{a}针织开衫叠穿衬衫，搭一只{c}斜挎包。",
               "{a}外套搭圆领毛衣，出门系一条{c}薄围巾。"),
    "daily": ("{a}直筒裤配纯色衬衫，{c}用在小包上就好。",
              "{a}上衣搭牛仔裤，给包带挂个{c}小挂件。",
              "{a}开衫配圆领内搭，手表可以选{c}表带。"),
}
_DETAIL = ("用{c}表带点缀，包和鞋尽量选同一色系。",
           "选一双{c}短袜，只在脚踝处露出一点颜色。",
           "把{c}留给随身小包，衣服上的图案尽量简单。",
           "用{c}小挂件点缀包带，鞋面尽量选纯色。")
_NO_COLOR = ("把衣领和袖口理平整，包和鞋选相近的质感。",
             "鞋和包只留一处金属装饰，细节更干净利落。")


def _context(f, scene):
    lo, hi = f.get("low"), f.get("high")
    known = life._number(lo, -100, 65) and life._number(hi, -100, 65) and lo <= hi
    if (known and hi <= 6) or (not known and "很冷" in scene and "不冷" not in scene):
        return "cold"
    if re.search("旅行|旅游|户外|爬山|步行|跑步|登山|运动|骑行", scene):
        return "active"
    if (known and hi >= 28) or (not known and re.search("下午热|中午热|很热|闷热|炎热", scene)):
        return "hot"
    label = f.get("summary") or ""
    if not known and not label and not re.search("没雨|没下雨|不下雨|没有雨|不会下雨|不下雪", scene):
        label = "雨" if re.search("下雨|有雨|阵雨|小雨|中雨|大雨|下雪", scene) else ""
    if re.search("雨|雪|雷暴|冰雹", label) or (
            life._number(f.get("rain"), 0, 100) and f["rain"] >= 40):
        return "wet"
    if re.search("通勤|会议|开会|面试|商务|客户|见客|上班|上台|答辩|正式|汇报", scene):
        return "formal"
    if (known and lo < 10) or (not known and re.search("早晚凉|早晚冷|早上冷|晚上凉|很冷|降温", scene)):
        return "chilly"
    return "daily"


def _clothes(result, prefs, forecast, avoid, seed, alt):
    color, accent = result["color"], result["accent"]
    items, scene = prefs.get("items", []), prefs.get("scene") or ""
    text = life.outfit(items, forecast, scene, color, alt, avoid)
    # 只替换 life 给空衣柜的通用示例，保留它选择的单品、随身物件及天气提醒。
    text = re.sub(r"如果有合适的单品，试试[^。]+。", "", text)
    text = text.replace(f"有{color}配饰再点缀即可。", "")
    dressed = any(isinstance(x, str) and x.strip() and x.strip() in text
                  and life._kind(x) in ("one", "upper", "lower", "over") for x in items)
    context = _context(forecast or {}, scene)
    point = color and (color not in _EASY or accent and accent not in _EASY)
    choices = () if dressed else (_POINT if point else _LOOKS)[context]
    if point and accent not in _EASY:
        accent = ""
    for pool in (choices, _DETAIL if color else (), _NO_COLOR):
        for i in range(len(pool)):
            look = pool[(seed + i) % len(pool)].format(c=color, a=accent)
            if any(word in text and word in look for word in ("围巾", "手表", "帽", "包", "袜")):
                continue
            if not life._blocked(look, avoid):
                result["look"] = look
                if dressed or pool is not choices:
                    result["outfit"] = text + look
                else:
                    result["outfit"] = "试试" + look + text
                return
    result["outfit"] = text


def match(day, cal, prefs, forecast=None, alt=False):
    """同一日期、命盘和偏好复现同一套搭配，alt 切换另一套。"""
    result = dict.fromkeys(("color", "hex", "accent", "accent_hex", "why", "outfit", "look"), "")
    pillars = (cal.get("personal") or {}).get("pillars", "")
    # 稳定轮换同一五行的不同深浅，不使用名字、地址，不依赖随机进程种子。
    seed = day.toordinal() + sum((i + 1) * ord(ch) for i, ch in enumerate(pillars)) + int(alt)
    avoid = [x.strip() for x in prefs.get("avoid", []) if isinstance(x, str) and x.strip()]
    if prefs.get("color", True):
        result.update(_colors(cal, seed, avoid))
    if prefs.get("outfit", True):
        _clothes(result, prefs, forecast, avoid, seed, alt)
    return result
