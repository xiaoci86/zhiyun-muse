"""离线热带黄道简盘。算法、近似范围及可核对数据见 references/astro.md。"""
from __future__ import annotations

from datetime import datetime, timezone
from math import atan2, ceil, cos, degrees, radians, sin, sqrt, tan

if __package__:
    from . import east
    from .vendor.lunar_python.util import ShouXingUtil as _SunMoon
else:
    import east
    from vendor.lunar_python.util import ShouXingUtil as _SunMoon


_J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
_SIGNS = "白羊座 金牛座 双子座 巨蟹座 狮子座 处女座 天秤座 天蝎座 射手座 摩羯座 水瓶座 双鱼座".split()

# JPL solar system dynamics, Approximate Positions of the Planets, tables 2a/2b.
# 元素依次为 a, e, I, L, 近日点黄经、升交点黄经及其每世纪变化。地球取地月质心。
_ORBIT = {
    "地球": ((1.00000018, .01673163, -.00054346, 100.46691572, 102.93005885, -5.11260389),
           (-.00000003, -.00003661, -.01337178, 35999.37306329, .31795260, -.24123856)),
    "水星": ((.38709843, .20563661, 7.00559432, 252.25166724, 77.45771895, 48.33961819),
           (0, .00002123, -.00590158, 149472.67486623, .15940013, -.12214182)),
    "金星": ((.72332102, .00676399, 3.39777545, 181.97970850, 131.76755713, 76.67261496),
           (-.00000026, -.00005107, .00043494, 58517.81560260, .05679648, -.27274174)),
    "火星": ((1.52371243, .09336511, 1.85181869, -4.56813164, -23.91744784, 49.71320984),
           (.00000097, .00009149, -.00724757, 19140.29934243, .45223625, -.26852431)),
    "木星": ((5.20248019, .04853590, 1.29861416, 34.33479152, 14.27495244, 100.29282654),
           (-.00002864, .00018026, -.00322699, 3034.90371757, .18199196, .13024619)),
    "土星": ((9.54149883, .05550825, 2.49424102, 50.07571329, 92.86136063, 113.63998702),
           (-.00003065, -.00032044, .00451969, 1222.11494724, .54179478, -.25015002)),
    "天王星": ((19.18797948, .04685740, .77298127, 314.20276625, 172.43404441, 73.96250215),
             (-.00020455, -.00001550, -.00180155, 428.49512595, .09266985, .05739699)),
    "海王星": ((30.06952752, .00895439, 1.77005520, 304.22289287, 46.68158724, 131.78635853),
             (.00006447, .00000818, .00022400, 218.46515314, .01009938, -.00606302)),
}
_EXTRA = {
    "木星": (-.00012452, .06064060, -.35635438, 38.35125),
    "土星": (.00025899, -.13434469, .87320147, 38.35125),
    "天王星": (.00058331, -.97731848, .17689245, 7.67025),
    "海王星": (-.00041348, .68346318, -.10162547, 7.67025),
}
# 接近星座分界则保留空白。经验安全带，不是精度保证。
_MARGIN = {"太阳": .015, "月亮": .06, "水星": .1, "金星": .18, "火星": .24,
           "木星": .65, "土星": .95, "天王星": .55, "海王星": .35, "上升": .4}


def _xy(name, t):
    """给出日心 J2000 黄道平面上的投影，单位 AU。"""
    base, change = _ORBIT[name]
    a, e, inc, lon, peri, node = [v + t * rate for v, rate in zip(base, change)]
    m = lon - peri
    if name in _EXTRA:
        b, c, s, f = _EXTRA[name]
        m += b*t*t + c*cos(radians(f*t)) + s*sin(radians(f*t))
    m = radians(m % 360)
    ecc = m
    for _ in range(6):
        ecc -= (ecc - e*sin(ecc) - m) / (1 - e*cos(ecc))
    u, v = a*(cos(ecc)-e), a*sqrt(1-e*e)*sin(ecc)
    w, n = radians(peri-node), radians(node)
    x = u*cos(w) - v*sin(w)
    y = (u*sin(w) + v*cos(w))*cos(radians(inc))
    return x*cos(n)-y*sin(n), y*cos(n)+x*sin(n)


def _longitudes(instant, coords=None):
    d = (instant - _J2000).total_seconds() / 86400
    t = (d + _SunMoon.dtT(d)) / 36525
    nut = _SunMoon.nutationLon2(t)
    out = {"太阳": degrees(_SunMoon.saLon(t, -1)) % 360,
           "月亮": degrees(_SunMoon.mLon(t, -1) + nut) % 360}
    x0, y0 = _xy("地球", t)
    offset = (5028.79*t + 1.112*t*t) / 3600 + degrees(nut)
    for name in _ORBIT:
        if name != "地球":
            x, y = _xy(name, t)
            out[name] = (degrees(atan2(y-y0, x-x0)) + offset) % 360
    if coords is not None:
        # 当地恒星时与地平圈东半侧求黄道交点。UTC 代 UT1。
        lat, lon = coords
        eps = radians(23.4393 - .0000004*d)
        gmst = 18.697375 + 24.065709824279*d + .0000258*t*t
        lst = radians((gmst*15 + lon) % 360) + nut*cos(eps)
        out["上升"] = degrees(atan2(cos(lst), -sin(lst)*cos(eps)-tan(radians(lat))*sin(eps))) % 360
    return out


def _stable(values, margin):
    indices = {int(x // 30) for x in values}
    if len(indices) != 1 or any(min(x % 30, 30-x % 30) <= margin for x in values):
        return ""
    return _SIGNS[indices.pop()]


def _chart(birth, coords):
    day, start, end, unknown, first, last, repeated = east._inputs(birth)
    if coords is not None:
        if (not isinstance(coords, (tuple, list)) or len(coords) != 2
                or not all(type(x) in (int, float) and -limit <= x <= limit
                           for x, limit in zip(coords, (90, 180)))):
            raise ValueError("请按 [纬度, 经度] 提供出生地坐标，东经、北纬取正值。")
    notes = []
    if repeated:
        notes.append("当地时钟回拨，出生时刻有两种可能，不列上升")
    elif unknown or start.replace(second=0) != end.replace(second=0):
        notes.append("出生时刻未定到分钟，不列上升")
    elif coords is None:
        notes.append("缺出生地坐标，不列上升")
    elif abs(coords[0]) >= 65:
        notes.append("高纬度地区暂不列上升")

    # 对整个出生区间检查是否换座，避免把中午当成默认出生时刻。
    steps = max(1, ceil((last-first).total_seconds()/3600))
    samples = [_longitudes(first + (last-first)*i/steps, None if notes else coords)
               for i in range(steps+1)]
    signs, omitted = {}, []
    for name in samples[0]:
        sign = _stable([item[name] for item in samples], _MARGIN[name])
        if sign:
            signs[name] = sign
        else:
            omitted.append(name)
    if omitted:
        notes.append("、".join(omitted) + "可能跨星座分界，暂不判定")
    return day, signs, notes


# 本地原创提问与自省练习，不是基于星位算出的事件或概率。
_NUMBER = ("", "发起", "协作", "表达", "秩序", "探索", "照顾", "深究", "统筹", "收尾")
_YEAR = (
    "", "找件一直想做的小事，定下第一次尝试的日期。", "想想哪件事一个人扛了太久，试着约个搭档。",
    "把一段经历讲给陌生人听，留意他们对哪句话最感兴趣。", "给经常出错的环节补一张检查单。",
    "给自己留一个月试试新爱好，再决定要不要长期投入。", "照顾别人之前，给自己的日历也留个空位。",
    "挑一个反复冒出来的问题，读一本专门讲它的书。", "翻看上一年的日程，看看花时间最多的事值不值得。",
    "给一件悬了太久的事定个收尾日，哪怕只整理出一份交接记录。",
)
_PROMPTS = {
    "general": (
        "别人还在讨论，你会先把样品做出来吗？动手前留一句「这次想验证什么」。",
        "换掉一件用了很久的东西，你会先看手感还是参数？留意熟悉感对选择的影响。",
        "遇到新鲜事会连开十个页面吗？关掉之前，给朋友讲清最有用的一个发现。",
        "见到朋友突然沉默，你会忍不住猜原因吗？可以先问一句「想我陪着还是想静静？」",
        "想想最近一次特别有成就感的时刻。当时让你开心的是被看见，还是做出了满意的作品？",
        "小细节总让你放不下吗？下一次动手前，先写下什么样就算做完。",
        "替大家选餐厅时，留意自己有没有悄悄删掉最喜欢的那家。",
        "有件事你一直想追问却没开口吗？把最想知道的事实和自己的猜测分开写。",
        "规划一趟旅行时，你最先查什么？给随机发现留一点空档，也给返程留出时间。",
        "列计划时常常先想到责任吗？给一件纯粹喜欢的事也排个日期。",
        "听见「一直这样做」就想试个新办法吗？用一个小样验证它能帮到谁。",
        "一首歌就能让你想起很多事吗？把那个画面记下来，挑一个今天能实现的小愿望。",
    ),
    "work": (
        "开会想直接定方案时，先用一句话讲清最需要验证的假设。",
        "接到模糊任务，先请对方拿一份他们认可的成品作参照。",
        "点子太多时，把本周能做的一个写在最上面，其他先放进备选。",
        "同事说「都可以」时，问问他最担心的一个结果是什么。",
        "汇报时带上最有说服力的一页作品，也点出谁解决了哪道难题。",
        "发稿前约好只检查哪三项，给改动设个截止时间。",
        "两个方案都说得通，可以请拍板人先选最重要的一项标准。",
        "意见冲突时，把分歧写成一个能查证的问题，带着证据再聊。",
        "聊完愿景，把第一周能交的东西说具体，让搭档知道从哪儿接手。",
        "接新任务前，把手头两项工作的时间摆出来，请负责人排一下先后。",
        "改流程前，先找一位天天在用它的同事，一起看一次卡在哪步。",
        "听到「想要更有感觉」时，先给两张风格不同的参考图让对方选。",
    ),
    "money": (
        "限时折扣让你着急吗？关掉倒计时，再想想原来有没有这项需求。",
        "遇到质感很好的东西，回忆一下上次同类物品实际用了几回。",
        "试用服务开得多了，翻一遍自动续费列表，看看哪些功能重叠。",
        "替家人添东西之前，先问问他们眼下真正缺什么。",
        "挑礼物时，想想你更想让对方记住价格，还是记住某个共同回忆。",
        "算完优惠，再看一眼为了凑单多买的东西到底用不用得上。",
        "朋友聚会不好意思问怎么分账时，试着在下单前把规则说清。",
        "遇到说不清的收费项目，单独列出来，找服务方核对原始明细。",
        "给旅行做预算时，把那些小额交通和临时体验也列出来。",
        "复盘这周的开销，看看省下的一笔钱让你多花了多少时间。",
        "想试新设备时，先列出旧设备确实完成不了的一件事。",
        "为心情下单之前，给自己十分钟散个步，回来看看还喜不喜欢。",
    ),
    "love": (
        "想快点知道对方心意，可以发一次有具体时间的邀请，也给对方说不的空间。",
        "什么小事能让你感觉到被在乎？把其中一件具体说给对方听。",
        "聊天突然冷场，不妨讲一件今天的小插曲，听听对方想接哪一句。",
        "期待被照顾时，试试直说「我今天想有人听我讲十分钟」。",
        "这次见面想让对方感到被重视，挑一件你真心欣赏的小事说出来。",
        "想替对方解决麻烦时，先问「你想听建议，还是想我陪一会？」",
        "约会地点不用每次都说随便，给一个你真想去的选项。",
        "等消息时容易反复揣测吗？试着聊聊两个人各自舒服的联系频率。",
        "如果你想有独处时间，可以同时说清下次想一起做的事。",
        "除了商量以后的安排，也问一句「这个周末怎样过你会开心？」",
        "关系里的习惯可以商量，先问问彼此最想保留的私人空间是什么。",
        "把理想中的浪漫场景说得具体一点，给对方一个表达不同喜好的机会。",
    ),
}


def _reduce(n):
    return 1 + (n - 1) % 9


def reading(birth: dict, coords=None, topic="general", year=None) -> dict:
    """纯函数。只返回推算结果，不回显出生地、生日或坐标。"""
    if not isinstance(topic, str) or topic not in (*_PROMPTS, "year"):
        raise ValueError("请在综合、工作、财运、感情或年度中选一个主题。")
    if year is not None and (type(year) is not int or not 1900 <= year <= 2100):
        raise ValueError("请指定 1900 至 2100 年间的公历年份。")
    if topic == "year" and year is None:
        raise ValueError("请确认需要解读的公历年份。")
    day, signs, notes = _chart(birth, coords)
    number = _reduce(day.year + day.month + day.day)
    personal_year = None
    if topic == "year":
        personal_year = _reduce(year + day.month + day.day)
        theme = (f"{year} 个人年 {personal_year} · {_NUMBER[personal_year]}。"
                 + _YEAR[personal_year])
    else:
        anchor = {"general": "太阳", "work": "水星", "money": "金星", "love": "金星"}[topic]
        if anchor not in signs:
            anchor = next((item for item in ("太阳", "月亮", "水星", "金星", "火星")
                           if item in signs), None)
        if anchor:
            sign = signs[anchor]
            theme = f"从{anchor}{sign}看，" + _PROMPTS[topic][_SIGNS.index(sign)]
        else:
            theme = f"用生命灵数 {_NUMBER[number]} 做个练习。" + _YEAR[number]

    asc = signs.get("上升", "")
    houses = {name: 1 + (_SIGNS.index(sign)-_SIGNS.index(asc)) % 12
              for name, sign in signs.items() if name != "上升"} if asc else {}
    shown = [name+signs[name] for name in ("太阳", "月亮", "上升") if name in signs]
    shown.append(f"生命灵数 {number} · {_NUMBER[number]}")
    note = "。".join(notes) + "。" if notes else ""
    lines = ["　".join(shown), theme]
    if note:
        lines.append(note)
    return {"text": "\n".join(lines), "sun": signs.get("太阳", ""), "moon": signs.get("月亮", ""),
            "ascendant": asc, "signs": signs, "houses": houses, "number": number,
            "personal_year": personal_year, "theme": theme, "note": note}
