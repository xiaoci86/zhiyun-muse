"""个人日签。图文同源，只使用推演结果和公开搭配文案，不读取原始档案。"""
from html import escape
import re
import scenery
import oracle

INK = "#0d2030"
PAPER = "#f7f2e6"
GOLD = "#f5d296"
JADE = "#96ded0"
PEACH = "#ffac92"
SERIF = "'Noto Serif CJK SC','Source Han Serif SC','Songti SC','STSong','SimSun',serif"
SANS = "'PingFang SC','Microsoft YaHei','Noto Sans CJK SC','WenQuanYi Micro Hei',sans-serif"


def _lines(text, limit):
    """尽量沿标点分句，避免末行只剩一两个字。"""
    if len(text) <= limit:
        return [text]
    target = (len(text) + 1) // 2 if len(text) <= 2 * limit else limit
    choices = [i for i in range(max(1, min(len(text)-limit, limit-5)), limit+1)
               if text[i] not in "，。！？、」）”』：；" and text[i-1] not in "「『（“"]
    pos = min(choices or [limit], key=lambda i: abs(i-target) - 5*(text[i-1] in "，。！？"))
    return [text[:pos]] + _lines(text[pos:], limit)


def _symbol(key, x, y, color):
    paths = {
        "money": '<circle r="29"/><circle r="23" stroke-width="1.4"/><path d="M-8-8H8V8H-8Z"/>',
        "work": '<path d="M-34 19-19-4-14 2 0-19 14 2 20-5 34 19Z M-24 19-14 2M24 19 14 2M-7-7 0-2 7-7 M0-19V-37L18-31 0-25"/>',
        "love": '<path d="M0 27C-49-6-22-35 0-12C22-35 49-6 0 27Z M0-12C-18 3 1 14 8-1C16-19-14-29-21-9"/>',
    }
    return (f'<g transform="translate({x} {y})" fill="none" stroke="{color}" stroke-width="3" '
            f'stroke-linecap="round" stroke-linejoin="round">{paths[key]}</g>')


def svg(day, cal, reading, palette, *, focus=""):
    """返回可直接查看的独立 SVG。只嵌入本地矢量路径和文字。"""
    if not reading.get("relation"):
        raise ValueError("个人日签需要本次或已保存的八字。")
    content = [scenery.art(reading["element"], day.toordinal())]
    put = content.append

    def label(x, y, text, size, fill=PAPER, *, center=False, serif=False, weight=400, gap=0):
        anchor = "middle" if center else "start"
        put(f'<text x="{x}" y="{y}" font-family="{SERIF if serif else SANS}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-size="{size}" letter-spacing="{gap}" fill="{fill}">{escape(text)}</text>')

    def rule(y, mark=False):
        line = "M76 0H513 M567 0H1004" if mark else "M76 0H1004"
        put(f'<path transform="translate(0 {y})" d="{line}" stroke="{GOLD}" opacity=".32" stroke-width="1.6"/>')
        if mark:
            put(f'<path transform="translate(540 {y})" d="M0-9Q2-2 13 0Q2 2 0 9Q-2 2-13 0Q-2-2 0-9" fill="{GOLD}"/>')

    # 左上保留牌名与两套日期，右上为流日山水。
    put('<rect x="78" y="43" width="52" height="52" rx="10" fill="#bd5341"/>'
        '<rect x="83" y="48" width="42" height="42" rx="7" fill="none" stroke="#ffdcc1"/>')
    label(104, 82, "运", 34, center=True, serif=True, weight=700)
    label(151, 82, "知运  ·  "+reading["master"], 33, GOLD, gap=4)
    label(72, 202, reading["title"], 100, "#fff0c9", serif=True, weight=700, gap=11)
    label(79, 259, f"{day.year}年{day.month}月{day.day}日   周{'一二三四五六日'[day.weekday()]}", 35, gap=2)
    lunar = cal['lunar'].split("年")[-1]
    term = " · "+cal["term"] if cal["term"] else ""
    label(79, 308, f"农历{lunar}  ·  {cal['ganzhi']}日{term}", 33, GOLD, gap=1)

    lead = _lines(reading["lead"], 20)
    y = 550
    for line in lead:
        label(540, y, line, 45, "#ffe3b3", center=True, serif=True, weight=700, gap=1)
        y += 66
    y -= 12
    rule(y, True)

    colors = {"money":GOLD, "work":JADE, "love":PEACH}
    for index,(key,title) in enumerate(oracle.sections(focus)):
        color = colors[key]
        summary,_,advice = reading[key].partition("。")
        height = 195 if advice else 166
        mid = y+height//2
        _title_x = 149
        put(_symbol(key, _title_x, mid-26, color))
        label(_title_x, mid+51, title, 39, color, center=True, serif=True, weight=700, gap=3)
        label(263, mid-15 if advice else mid+14, summary+"。", 43, weight=600)
        if advice:
            label(263, mid+49, advice, 38, "#d3e1e5")
        y += height
        rule(y, index==2)

    # 宜与忌并列，条目太长时沿顿号分别换行。
    pairs = [("宜", reading["yi"], JADE), ("忌", reading["ji"], PEACH)]
    split = max(len(v) for _,v,_ in pairs)>9
    y += 85 if split else 76
    for i,(title,value,color) in enumerate(pairs):
        x = 79+478*i
        put(f'<rect x="{x}" y="{y-33}" width="66" height="66" rx="15" fill="{color}" fill-opacity=".1" stroke="{color}" stroke-width="2"/>')
        label(x+33, y+15, title, 43, color, serif=True, weight=700, center=True)
        lines = value.split("、",1) if split else [value]
        for j,line in enumerate(lines):
            label(x+89,y+13+51*j-25*(len(lines)-1),line,min(39,359//len(line)))
    y += 98 if split else 84
    for i,line in enumerate(_lines(reading["caution"], 21)):
        if i == 0:
            label(79, y, "注意", 35, GOLD, weight=600)
        label(184, y, line, 37)
        y += 54
    y -= 5
    if palette["color"] or palette["look"]:
        rule(y)
        y += 83
        if palette["color"]:
            label(79, y, "幸运色", 40, GOLD, serif=True, weight=700, gap=3)
            for i,(name,swatch) in enumerate([("color","hex"),("accent","accent_hex")]):
                if not palette[name]:
                    continue
                value = palette[swatch]
                if not re.fullmatch("#[0-9a-fA-F]{6}",value):
                    raise ValueError("请核对配色。")
                x = 296+i*369
                put(f'<circle cx="{x}" cy="{y-14}" r="31" fill="{value}" stroke="#fff2d3" stroke-width="2.5"/>')
                label(x+52, y, ("点缀 · " if i else "")+palette[name], 36)
            y += 78
        if palette["look"]:
            label(79, y, "穿搭", 39, GOLD, serif=True, weight=700, gap=3)
            for line in _lines(palette["look"], 19):
                label(263, y, line, 38)
                y += 55
        else:
            y -= 22
    y += 6
    rule(y, True)
    label(540, y+59, "知运  ·  八字日签     民俗参考", 28, "#bdc6c3", center=True, gap=4)
    h = y+114
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{h}" viewBox="0 0 1080 {h}" '
            f'role="img" aria-labelledby="heading"><title id="heading">知运 · {day} · {escape(reading["title"])}</title>'
            f'<rect width="1080" height="{h}" fill="{INK}"/>' + "".join(content) +
            f'<rect x="25" y="25" width="1030" height="{h-50}" rx="18" stroke="{GOLD}" '
            'stroke-width="1.4" opacity=".45" fill="none"/></svg>')
