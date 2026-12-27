"""知运竖版对话图。静态 SVG，只绘制本次指定的字段，四柱图仅供本人私聊，不读取档案或加载资源。"""
from __future__ import annotations

from html import escape
from math import cos, pi, sin
from random import Random
import unicodedata


_SERIF = "Noto Serif SC,Noto Serif CJK SC,Songti SC,STSong,SimSun,serif"
_SANS = "Noto Sans SC,Noto Sans CJK SC,PingFang SC,Microsoft YaHei,sans-serif"
_IVORY, _GOLD, _FOG = "#fff4d9", "#edc88e", "#bfced7"
_POSITIONS = ("现状", "阻力", "下一步")

_DEFS = """<defs>
  <linearGradient id="bg" x2="0" y2="1">
    <stop stop-color="#1c3950"/><stop offset=".45" stop-color="#102336"/>
    <stop offset="1" stop-color="#091524"/>
  </linearGradient>
  <linearGradient id="sky" x2="0" y2="1">
    <stop stop-color="#0c1930"/><stop offset=".51" stop-color="#285269"/>
    <stop offset=".83" stop-color="#9cb7b1"/><stop offset="1" stop-color="#f1be87"/>
  </linearGradient>
  <linearGradient id="moon" x2=".27" y2="1">
    <stop stop-color="#fff8d4"/><stop offset=".55" stop-color="#ffe0a8"/>
    <stop offset="1" stop-color="#e49763"/>
  </linearGradient>
  <radialGradient id="halo">
    <stop stop-color="#ffdfa2" stop-opacity=".78"/><stop offset=".56" stop-color="#f8b766" stop-opacity=".3"/>
    <stop offset="1" stop-color="#ffcd94" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ridge" x2="0" y2="1">
    <stop stop-color="#24485b"/><stop offset="1" stop-color="#102336"/>
  </linearGradient>
  <radialGradient id="back">
    <stop stop-color="#286070"/><stop offset="1" stop-color="#112b42"/>
  </radialGradient>
  <linearGradient id="face" x2=".5" y2="1">
    <stop stop-color="#fff3d1"/><stop offset="1" stop-color="#dbab76"/>
  </linearGradient>
</defs>"""


def _plain(s, limit):
    if not isinstance(s, str) or len(s) > 128:
        raise ValueError("图卡内容应为短句。")
    s = " ".join("".join(" " if unicodedata.category(c).startswith("C") else c
                         for c in unicodedata.normalize("NFC", s)).split())
    if not 1 <= len(s) <= limit:
        raise ValueError(f"请为图卡提供 1 到 {limit} 字的短句。")
    return s


def _t(x, y, value, size, color=_IVORY, *, serif=False, anchor="middle", weight=500):
    font = _SERIF if serif else _SANS
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">'
            f'{escape(str(value))}</text>')


def _spark(x, y, r, color=_GOLD):
    return (f'<path transform="translate({x} {y}) scale({r})" fill="{color}" stroke="none" '
            'd="M0 -1Q.075 -.06 .73 0Q.075 .06 0 1Q-.075 .06 -.73 0Q-.075 -.06 0 -1Z"/>')


def _stars(height=365, count=83, seed=1):
    # 独立种子仅用于固定装饰图案，不参与抽签或抽牌。
    rng = Random(seed)
    dots = (f'<circle cx="{rng.randrange(1080)}" cy="{rng.randrange(height)}" '
            f'r="{rng.choice((1,1.5,2,2.5))}"/>' for _ in range(count))
    return '<g fill="#ffedc2" opacity=".58">' + "".join(dots) + '</g>'


def _wheel(x, y, r, count, color=_GOLD):
    lines = []
    for i in range(count):
        a = i * 2 * pi / count
        k = r * (0.88 if i % 6 == 0 else 0.93 if i % 3 == 0 else 0.97)
        lines.append(f'M{cos(a)*r:.1f} {sin(a)*r:.1f}L{cos(a)*k:.1f} {sin(a)*k:.1f}')
    return (f'<g transform="translate({x} {y})" fill="none" stroke="{color}" stroke-width="1.7">'
            f'<circle r="{r+7}"/><circle r="{r*.9:.1f}" stroke-dasharray="2 8"/>'
            f'<path d="{"".join(lines)}"/></g>')


def _ridge(anchors, rng, fill, edge):
    # 线性山形加入有层次的起伏，轮廓沿山脊描金。
    def edge_points(x, y, x1, y1):
        if x1 - x < 8:
            yield f"{x} {y}"
            return
        mid = (x + x1) // 2
        h = round((y + y1) / 2 + rng.uniform(-1, 1) * (x1 - x) ** 0.59)
        yield from edge_points(x, y, mid, h)
        yield from edge_points(mid, h, x1, y1)

    points = [p for a, b in zip(anchors, anchors[1:]) for p in edge_points(*a, *b)]
    points.append(f"1080 {anchors[-1][1]}")
    return (f'<path d="M{" ".join(points)}V545H0Z" fill="{fill}" stroke="{edge}" '
            f'stroke-width="2" stroke-opacity=".52" stroke-linejoin="round"/>')


def _landscape():
    rng = Random(12)
    parts = [
        '<rect width="1080" height="485" fill="url(#sky)"/>', _stars(),
        '<ellipse cx="540" cy="265" rx="363" ry="257" fill="url(#halo)"/>',
        '<g fill="none" stroke="#f7d6a1" opacity=".68" stroke-width="2">'
        '<path d="M0 145Q165 42 330 231T682 304T1080 76" opacity=".43"/>'
        '<path d="M31 200l68 -32 40 -84 52 35 54 -22 23 56 63 21M798 156l66 -55 32 65 87 53 33 -78 59 -22"/>'
        '<ellipse cx="540" cy="285" rx="432" ry="123" transform="rotate(-12 540 285)"/></g>',
        *(_spark(*s) for s in [(99,168,16),(139,84,9),(191,119,18),(245,97,8),(268,153,11),
                               (864,101,17),(896,166,10),(983,219,20),(1016,141,12),(751,62,10)]),
        _wheel(540, 270, 223, 120), _spark(540, 42, 26),
        '<circle cx="540" cy="270" r="181" fill="url(#moon)"/>',
        '<circle cx="540" cy="270" r="188" stroke="#ffeabe" fill="none" stroke-width="2"/>',
        _t(532, 292, "知 运", 110, "#182e40", serif=True, weight=800),
        '<path d="M475 334h43m44 0h43" stroke="#8e4f39" stroke-width="2"/>',
        _spark(540, 334, 15, "#a74d31"),
    ]
    # 长云与涡纹。
    cloud = ('<g fill="none" stroke="#fcd89b" stroke-width="2.4" opacity=".84">'
             '<path d="M0 0h110c27 0 27 -28 52 -28 29 0 31 23 11 23 -14 0 -10 -13 -1 -11'
             'M186 -7h75c25 0 26 -25 47 -25s29 25 57 25h57M205 -16h55q16 0 23 -16'
             'q28 -39 66 -8 17 20 45 20h50M60 12h205q15 0 29 -17t28 0q14 17 36 17h94'
             'M247 25h87m15 0h36m57 -32h37"/></g>')
    parts += ['<g transform="translate(-75 273)">' + cloud + '</g>',
              '<g transform="translate(1149 322) scale(-1 1)">' + cloud + '</g>']
    for anchors, fill, ink in (
        ([(0,316),(112,365),(215,303),(374,399),(420,358),(550,432),(658,385),
          (715,397),(782,344),(846,376),(919,335),(1080,293)], "#648993", "#fff6cd"),
        ([(0,358),(88,309),(219,399),(292,365),(443,436),(510,402),(585,440),
          (702,380),(781,406),(969,308),(1080,360)], "#3c6b79", "#ecc192"),
        ([(0,333),(122,408),(210,367),(400,458),(510,436),(587,464),(661,432),
          (750,445),(876,360),(955,402),(1080,341)], "url(#ridge)", "#edcc97"),
        ([(0,389),(130,440),(248,420),(353,478),(516,497),(622,484),
          (812,451),(1005,386),(1080,408)], "#102336", "#7a978f"),
    ):
        parts.append(_ridge(anchors, rng, fill, ink))
    parts.extend(('<path d="M0 543h1080v12H0Z" fill="#102336"/>',
                  '<g fill="none" stroke="#23394a" stroke-width="4.5" stroke-linecap="round">'
                  '<path d="M742 276q16 -2 26 9 12 -19 29 -20M803 252q9 -1 16 5 8 -12 19 -13'
                  'M731 249q11 -1 19 6 8 -14 23 -15"/></g>'))
    return "".join(parts)


def _rule(y, a=105, b=975):
    return f'<path d="M{a} {y}H{b}" stroke="#99c2c5" stroke-width="1.6" opacity=".33"/>'


def _symbol(i):
    if i == 0:
        mark = ('<circle r="40"/><path fill="#edc88e" d="M0 -40a40 40 0 0 0 0 80'
                'a20 20 0 0 0 0 -40a20 20 0 0 1 0 -40Z"/><circle cy="-20" r="6" fill="#edc88e"/>'
                '<circle cy="20" r="6" fill="#112336" stroke="none"/>')
    elif i == 1:
        mark = ('<circle r="33"/><ellipse rx="57" ry="14" transform="rotate(-32)"/>'
                '<path d="M-11 -31a33 33 0 0 1 22 62" opacity=".5"/>'
                + _spark(-31,-34,15) + _spark(42,14,10))
    else:
        mark = ('<path d="M-6 -43A42 42 0 1 0 38 20 36 36 0 0 1 -6 -43Z" fill="#edc88e"/>'
                + _spark(23,-20,32) + _spark(45,-39,9))
    return f'<g stroke="{_GOLD}" stroke-width="3" fill="none">{mark}</g>'


def _welcome():
    out = [_landscape(), _t(540, 605, "先为你排一张八字命盘", 55, serif=True, weight=700)]
    rows = (
        ("出生日期", "写明公历或农历，闰月请注明",
         '<rect x="-40" y="-32" width="80" height="71" rx="10"/>'
         '<path d="M-40 -11H40M-20 -44V-23M20 -44V-23M-22 6H-14M-4 6H4M14 6H22M-22 23H-14M-4 23H4"/>'),
        ("出生地点", "告诉我城市或出生时区就好",
         '<path d="M0 45Q-35 7 -35 -10A35 35 0 0 1 35 -10Q35 7 0 45Z"/>'
         '<circle cy="-10" r="13"/>'),
        ("出生时间", "几点几分，记不清可给范围或说不详",
         '<circle r="40"/><path d="M0 -24V0L19 11M0 -40V-34M40 0H34M0 40V34M-40 0H-34"/>'),
    )
    for i, (label, hint, icon) in enumerate(rows):
        y = 756 + i * 183
        out.extend([_rule(y-91), _t(261, y-5, label, 52, anchor="start", serif=True, weight=700),
                    _t(261, y+56, hint, 40, _FOG, anchor="start"),
                    f'<g transform="translate(164 {y})" fill="none" stroke="{_GOLD}" '
                    f'stroke-width="4" stroke-linecap="round" stroke-linejoin="round">{icon}</g>'])
    out.extend([_rule(1213), _spark(276, 1291, 16), _spark(804, 1291, 16),
                _t(540, 1308, "直接在私聊里回复", 47, _GOLD),
                _t(540, 1380, "不需要真名，保存前会先问你", 38, _FOG)])
    return "".join(out)


def _chart(data):
    """按年、月、日、时四个位置呈现。缺项不参与计数，不作排盘推断。"""
    if __package__:
        from .vendor.lunar_python.util import LunarUtil
    else:
        from vendor.lunar_python.util import LunarUtil
    pillars = data.get("pillars")
    if (not isinstance(pillars, list) or len(pillars) != 4 or
            any(not isinstance(x, str) or (x and x not in LunarUtil.JIA_ZI) for x in pillars)
            or not pillars[2]):
        raise ValueError("请按年、月、日、时给出四柱，日柱必填，其他不确定的柱用空字符串。")
    gan, zhi = LunarUtil.WU_XING_GAN, LunarUtil.WU_XING_ZHI
    stem = pillars[2][0]
    if data.get("element") != gan[stem]:
        raise ValueError("日主五行和日干不相符，请核对原盘。")
    colors = {"木": "#95ddba", "火": "#ff9b82", "土": "#e9bc95", "金": "#ffe192", "水": "#96d1ff"}
    counts = dict.fromkeys(colors, 0)
    out = [_landscape(), _t(540, 602, f"四柱命盘  ·  {stem}{gan[stem]}日主", 55, serif=True, weight=700)]
    for i, pt in enumerate(pillars):
        day = i == 2
        x = 186 + 236*i
        ink = _GOLD if day else _FOG
        if day:
            out += [f'<rect x="{x-101}" y="651" width="202" height="373" rx="22" '
                    f'fill="#403e39" stroke="{ink}" stroke-width="2.5"/>', _spark(x, 651, 19)]
        out += [_t(x, 721, "年月日时"[i]+"柱", 42, ink),
                f'<path d="M{x-64} 752h128" stroke="{ink}" stroke-opacity=".5" stroke-width="2"/>']
        for j, table in enumerate((gan, zhi)):
            y = 861 + 125*j
            if pt:
                elem = table[pt[j]]
                counts[elem] += 1
                out.append(_t(x, y, pt[j], 95, colors[elem], serif=True, weight=700))
            else:
                out.append(_t(x, y-12, "—", 52, "#7e95a4"))
    out += [_rule(1090, 103, 302), _rule(1090, 778, 977),
            _t(540, 1106, f"明面五行  ·  {sum(counts.values())} 字", 42, _IVORY)]
    for i, (elem, n) in enumerate(counts.items()):
        x = 165+i*185
        out += [_t(x, 1217, f"{elem} {n}", 51, colors[elem], serif=True, weight=700)]
    note = "只计已知干支，横线表示该柱未定" if "" in pillars else "只计天干地支，不含藏干，不论强弱"
    out += [_t(540, 1306, note, 39, _FOG), _t(540, 1384, "知运  ·  仅供本人私聊参考", 37, _GOLD)]
    return "".join(out)


def _foot(text):
    return _spark(540, 1292, 21) + _t(540, 1380, text, 37, _FOG)


def _lots(data):
    n = data.get("number")
    if type(n) is not int or not 1 <= n <= 999:
        raise ValueError("请提供正确的签号。")
    title = _plain(data.get("title"), 12)
    lines = data.get("lines")
    if not isinstance(lines, list) or len(lines) > 6:
        raise ValueError("签文最多 6 行。")
    lines = [_plain(s, 15) for s in lines]
    out = [_landscape(), _t(540, 596, f"第 {n} 签", 46, _GOLD),
           _t(540, 723, title, min(94, 850 // len(title)), serif=True, weight=700),
           _rule(796, 225, 490), _spark(540, 796, 18), _rule(796, 590, 855)]
    step = min(105, 427 // max(1, len(lines)))
    for i, s in enumerate(lines):
        out.append(_t(540, 1058 + (2*i-len(lines)+1)*step//2, s, 50, serif=True))
    return "".join(out) + _foot("知运  ·  民俗娱乐参考")

def _heading(title):
    return ('<g fill="none" stroke="#accec7" stroke-width="1.8" opacity=".39">'
            '<path d="M-18 275A323 323 0 0 0 229 -15M-18 294A342 342 0 0 0 248 -15'
            'M1098 275A323 323 0 0 1 851 -15M1098 294A342 342 0 0 1 832 -15"/>'
            '<path stroke-dasharray="3 9" d="M-18 312A360 360 0 0 0 266 -15'
            'M1098 312A360 360 0 0 1 814 -15"/></g>'
            + _spark(130, 181, 24) + _spark(950, 181, 24)
            + _stars(169, 28) + _t(540, 100, "知 运   ·   塔 罗", 40, _GOLD, serif=True)
            + _spark(338, 84, 14) + _spark(742, 84, 14)
            + _t(540, 222, title, 73, serif=True, weight=700))


# 易识别的牌组纹样。主牌使用象征图案，不复制实体牌面。
_GLYPHS = {
    "圣杯": "M-30 -23H30Q30 11 0 14Q-30 11 -30 -23ZM0 14V32M-18 32H18M-26 -10H26",
    "宝剑": "M0 -38L10 -14V18H-10V-14ZM0 -22V15M-24 18H24M0 18V38M-5 38H5",
    "权杖": "M-3 37L-5 -22 0 -32 5 -22 3 37ZM5 2Q27 0 28 -22Q9 -21 5 2M-4 -7Q-21 -7 -26 -31Q-9 -28 -4 -7",
    "星币": "M0 -31L19 25 -30 -10 30 -10 -19 25ZM0 -39A39 39 0 1 0 0 39A39 39 0 1 0 0 -39",
    "正义": "M0 -36V32M-12 32H12M-32 -20H32M-24 -20L-38 9H-10ZM-38 9Q-24 28 -10 9M24 -20L10 9H38ZM10 9Q24 28 38 9",
    "恋人": "M0 30C-80 -24 -17 -44 0 -15C17 -44 80 -24 0 30ZM-21 -4L-10 -1 0 11 12 -3 21 -4",
    "月亮": "M-4 -35A35 35 0 1 0 33 11A28 28 0 0 1 -4 -35ZM16 -34V-8M5 -21H27",
    "太阳": "M0 -23A23 23 0 1 0 0 23A23 23 0 0 0 0 -23M0 -29V-42M0 29V42M-29 0H-42M29 0H42M21 21L29 29M21 -21L29 -29M-21 21L-29 29M-21 -21L-29 -29",
    "世界": "M0 -37A37 37 0 1 0 0 37A37 37 0 1 0 0 -37M0 -37Q-34 0 0 37Q34 0 0 -37M-37 0H37M-34 -18H34M-34 18H34",
    "高塔": "M-15 -2L-24 34H24L14 -2ZM0 9V22M9 -40L-11 -19H4L-4 -7 20 -28H3Z",
    "命运之轮": "M0 -38A38 38 0 1 0 0 38A38 38 0 1 0 0 -38M0 -38V38M-38 0H38M-27 -27L27 27M-27 27L27 -27",
    "魔术师": "M0 0C-54 -74 -54 74 0 0C54 -74 54 74 0 0Z",
    "隐士": "M-19 -13H19L13 26H-13ZM-23 -13L0 -35 23 -13M-19 26H19M0 -3V14M-7 5H7",
    "愚者": "M-16 31L20 -35M12 -20L32 -5Q36 16 12 15Q-6 10 12 -20ZM9 -12L23 -7M-25 -13V9M-35 -2H-15",
    "女祭司": "M-37 -29H-17M17 -29H37M-33 -29V27H-21V-29M33 -29V27H21V-29M-37 27H37M-13 -4A13 13 0 0 0 13 -4A16 16 0 0 1 -13 -4Z",
    "女皇": "M-35 -19L-19 -3 0 -33 19 -3 35 -19 28 21H-28ZM-28 9H28M-30 29H30",
    "皇帝": "M-29 -26H29V-6Q30 23 0 37Q-30 23 -29 -6ZM0 -26V35M-29 -5H29",
    "教皇": "M-16 -30A10 10 0 1 0 -16 -10A10 10 0 1 0 -16 -30M16 -30A10 10 0 1 0 16 -10A10 10 0 1 0 16 -30M-10 -12L24 28M10 -12L-24 28M22 23L31 15M-22 23L-31 15",
    "战车": "M-33 -25L-22 2H20L26 -31H37M-18 -26H13L9 -9H-11ZM-19 7A11 11 0 1 0 -19 29A11 11 0 1 0 -19 7M19 7A11 11 0 1 0 19 29A11 11 0 1 0 19 7",
    "力量": "M-27 -14L-22 -32 -10 -22H10L22 -32 27 -14 20 16 0 34 -20 16ZM-17 -8L-9 -4M17 -8L9 -4M-5 5H5L0 11ZM0 11V17M-9 18H9",
    "倒吊人": "M-34 -32H34M0 -32L-13 -14 0 -5M0 -32V14M-20 -2L0 9 20 -2M0 15A10 10 0 1 0 0 35A10 10 0 1 0 0 15",
    "死神": "M-22 -33V34M-31 -25Q13 -39 34 6Q12 -13 -22 -9Z",
    "节制": "M-37 -24H-7Q-7 -5 -22 -5Q-37 -5 -37 -24ZM-22 -5V9M-30 9H-14M7 3H37Q37 22 22 22Q7 22 7 3ZM22 22V33M14 33H30M-3 -24Q16 -19 18 -7",
    "恶魔": "M-19 -9Q-34 -11 -29 -34Q-12 -16 0 -19Q12 -16 29 -34Q34 -11 19 -9L15 11 0 34 -15 11ZM-12 -2L-6 1M12 -2L6 1M0 7V19",
    "星星": "M0 -37L7 -14 26 -26 14 -7 37 0 14 7 26 26 7 14 0 37 -7 14 -26 26 -14 7 -37 0 -14 -7 -26 -26 -7 -14ZM0 -8V8M-8 0H8",
    "审判": "M-32 8L-15 0Q5 -8 17 -31L33 4Q6 -3 -11 10L-27 18ZM-12 11L-1 35 18 25 9 5M-2 20L9 16",
}


def _card(x, y, scale, name="", inverted=False):
    ink, bg = ("#18364a", "face") if name else (_GOLD, "back")
    glyph = next((path for token, path in _GLYPHS.items() if token in name), None)
    sign = (f'<path d="{glyph}" fill="none" stroke="{ink}" stroke-width="4" '
            'stroke-linejoin="round" stroke-linecap="round"/>' if glyph else
            f'<g transform="rotate(45)">{_spark(0, 0, 34, ink)}</g>' + _spark(0, 0, 52, ink))
    angle = 180 if inverted else 0
    frame = (f'<g stroke="{ink}" stroke-width="2" fill="none">'
             '<path d="M-81 -115Q-59 -115 -59 -137H59Q59 -115 81 -115V115'
             'Q59 115 59 137H-59Q-59 115 -81 115ZM-81 0L0 -111 81 0 0 111Z"/>'
             '<circle cy="-92" r="11"/><path d="M-10 84a13 13 0 0 0 20 0a10 10 0 1 1 -20 0Z"/>'
             '<path d="M-55 -75V-109H-30M55 -75V-109H30M-55 75V109H-30M55 75V109H30"/>'
             '</g>')
    return "".join([
        f'<g transform="translate({x} {y}) scale({scale}) rotate({angle})">',
        f'<rect x="-94" y="-150" width="188" height="300" rx="13" fill="url(#{bg})" stroke="{_GOLD}" stroke-width="3"/>',
        frame, _wheel(0, 0, 59, 48, ink), sign,
        *(_spark(dx, dy, 11, ink) for dx in (-40,40) for dy in (-91,91)), '</g>'])


def _deck(data):
    n = data.get("count", 1)
    if type(n) is not int or n not in (1, 3):
        raise ValueError("只支持单张或三张牌。")
    if n == 1:
        out = [_heading("选一张牌"), _t(540, 325, "心里想着你想问的事", 42, _FOG)]
        for x, side in zip((223,540,857), "左中右"):
            out.extend([_card(x, 705, 1.44), _t(x, 1043, side, 61, serif=True)])
        out.extend([_rule(1138), _t(540, 1233, "回复「左」「中」或「右」", 48, _GOLD)])
    else:
        out = [_heading("按顺序选三张牌"),
               _t(540, 320, "现状     ·     阻力     ·     下一步", 44, _FOG)]
        for i in range(6):
            x, y = 232 + i%3 * 308, 538 + i//3 * 429
            out.extend([_card(x, y, 1.03), _t(x, y+219, i+1, 52, serif=True)])
        out.append(_t(540, 1312, "回复三个不同编号，如 4、1、6", 45, _GOLD))
    out.append(_t(540, 1382, "回复后揭晓牌面", 37, _FOG))
    return "".join(out)


def _spread(data):
    cards = data.get("cards")
    if not isinstance(cards, list) or len(cards) not in (1, 3):
        raise ValueError("请提供一张或三张牌。")
    solo = len(cards) == 1
    out = [_heading("你的牌" if solo else "三张牌的启示")]
    for i, card in enumerate(cards):
        if not isinstance(card, dict) or card.get("direction") not in ("正位","逆位"):
            raise ValueError("请提供牌名、正逆位及一句牌意。")
        name, line = _plain(card.get("name"), 12), _plain(card.get("line"), 13)
        direction = card["direction"]
        inverted = direction == "逆位"
        if solo:
            out += [_card(540, 602, 1.88, name, inverted),
                    _t(540, 1010, name, min(80, 876//len(name)), serif=True, weight=700),
                    _t(540, 1100, direction, 45, _GOLD), _t(540, 1213, line, 51)]
        else:
            y = 470 + 326*i
            out += [_rule(y-164, 94, 986), _card(195, y, .87, name, inverted),
                    _t(340, y-64, f"{_POSITIONS[i]}  ·  {direction}", 38, _GOLD, anchor="start"),
                    _t(340, y+22, name, min(64, 644//len(name)), serif=True, anchor="start", weight=700),
                    _t(340, y+100, line, 44, _FOG, anchor="start")]
    return "".join(out) + _foot("知运  ·  仅供娱乐与自我探索")


def svg(kind: str, data: dict | None = None) -> str:
    """输出欢迎、私聊四柱、签诗或牌面。仅用指定字段，不传用户问题、姓名或出生日期。"""
    data = {} if data is None else data
    if not isinstance(data, dict):
        raise ValueError("请使用图卡对象。")
    if kind == "welcome":
        title, art = "在私聊里回复出生日期、出生城市或时区、出生时间，未知时间可以跳过", _welcome()
    elif kind == "chart":
        title, art = "四柱命盘，仅供本人私聊参考", _chart(data)
    elif kind == "lots":
        title, art = "签诗", _lots(data)
    elif kind == "deck":
        title, art = "选牌", _deck(data)
    elif kind == "spread":
        title, art = "牌面解读", _spread(data)
    else:
        raise ValueError("无法识别图卡类型。")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1440" viewBox="0 0 1080 1440" role="img" aria-labelledby="title">
<title id="title">知运 · {title}</title>
{_DEFS}
<rect width="1080" height="1440" fill="url(#bg)"/>
{art}
</svg>
"""
