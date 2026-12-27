"""知运 3∶4 分享卡。只传批准公开的通用签题、短句、配色、可选日期。
不读取用户档案。不接收 Markdown 文本。全部图形为静态路径，不加载外部资源。
"""

from __future__ import annotations

import html
import unicodedata


# 主墨色、远山、中景、日色、浅纸底、配色标记。
_PALETTES = (
    ("海蓝靛", "#193752", "#afbfc7", "#627e94", "#db985d", "#faf6ec", "#2d4b68"),
    ("暖红朱粉绯橙", "#682f37", "#e5bdaf", "#b56f5e", "#ea9853", "#fff8ef", "#b44738"),
    ("黄土棕褐咖米", "#553e2a", "#dfc9a3", "#a88552", "#df9444", "#fffaed", "#ac773b"),
    ("紫藤", "#442d51", "#c7bccf", "#817193", "#da9e76", "#f9f5f2", "#835f8c"),
    ("白金灰银", "#3d4546", "#c8d2d2", "#7c898c", "#d9a668", "#fcfaf4", "#e3e6e4"),
    ("玄黑", "#202d39", "#bac2cb", "#657682", "#cf8f62", "#f9f7f2", "#1d2936"),
    ("青翠绿", "#153f36", "#a4bcb1", "#4e8070", "#e2a466", "#f9f7ec", "#41856e"),
)


def _clean(value: str) -> str:
    text = unicodedata.normalize("NFC", str(value or ""))
    # 去除 XML 禁止的控制字符、不可见方向控制和未配对代理项。
    return " ".join("".join(c if c in "\r\n\t" or (
        unicodedata.category(c)[0] != "C" and ord(c) & 0xFFFF not in (0xFFFE, 0xFFFF)
    ) else " " for c in text).split())


def _width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WFA" or c in "WwMm" else 1.3 for c in s)


def _lines(text, limit, count):
    lines = []
    line = ""
    closing = "。，、！？；：）」』】》…,.!?”"
    for c in text:
        if _width(line + c) > limit and line:
            carry = ""
            if c in closing or line[-1] in "「『（【《“":
                carry = line[-1]
                line = line[:-1]
            if len(lines) == count - 1:
                lines.append(line.rstrip(closing)[:-1] + "…")
                return lines
            lines.append(line.strip())
            line = carry
        line += c
    if line.strip():
        lines.append(line.strip())
    return lines


def svg(theme: str, quote: str, color: str, date_label: str = "") -> str:
    """构建可独立打开的 UTF-8 SVG。签题建议 12 字内，分享短句 54 字内。"""
    name = _lines(_clean(theme) or "今日一签", 34, 1)[0]
    lines = _lines(_clean(quote) or "给今天留一点从容。", 34, 4)
    color = _lines(_clean(color), 21, 1)
    color = color[0] if color else ""
    date_label = _lines(_clean(date_label) or "每 日 一 签", 28, 1)[0]
    _, ink, far, middle, gold, paper, mark = next(
        (p for p in _PALETTES if any(c in color for c in p[0])), _PALETTES[-1])
    esc = html.escape
    title_size = min(76, int(1680 / max(1, _width(name))))
    quote_svg = "\n".join(
        f'<text x="540" y="{1016 + 68*i - 34*(len(lines)-1)}" font-size="45">{esc(t)}</text>'
        for i, t in enumerate(lines)
    )
    color_svg = ""
    if color:
        color_svg = f"""<g font-size="36" text-anchor="start">
  <circle cx="0" cy="0" r="16" fill="{mark}" stroke="{ink}" stroke-width="1.5"/>
  <text x="38" y="12">今日色 · {esc(color)}</text></g>"""
    color_x = int(540 - 9 * _width("今日色 · " + color) - 17)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1440" viewBox="0 0 1080 1440" role="img" aria-labelledby="title">
<title id="title">知运 · {esc(name)}</title>
<defs>
  <linearGradient id="sky" x2="0" y2="1"><stop stop-color="{paper}"/><stop offset="1" stop-color="{gold}" stop-opacity=".22"/></linearGradient>
  <linearGradient id="sun" x2="0" y2="1"><stop stop-color="{gold}"/><stop offset="1" stop-color="{paper}"/></linearGradient>
  <clipPath id="window"><path d="M94 703V490Q94 204 540 204T986 490V703Z"/></clipPath>
</defs>
<rect width="1080" height="1440" fill="{paper}"/>
<rect x="42" y="42" width="996" height="1356" rx="8" fill="none" stroke="{middle}" stroke-opacity=".6" stroke-width="2"/>
<g fill="{ink}" font-family="Noto Serif CJK SC,Noto Serif SC,Songti SC,SimSun,serif">
<text x="102" y="148" font-size="59" font-weight="bold">知 运</text>
<text x="978" y="144" font-size="35" text-anchor="end">{esc(date_label)}</text>
<g clip-path="url(#window)">
<rect x="94" y="194" width="892" height="509" fill="url(#sky)"/>
<g fill="none" stroke="{gold}" stroke-width="2" stroke-opacity=".8">
  <circle cx="570" cy="428" r="206"/>
  <circle cx="570" cy="428" r="177" stroke-dasharray="2 9"/>
  <path d="M112 424Q313 401 601 414T1046 392" opacity=".5"/>
</g>
<circle cx="570" cy="428" r="143" fill="url(#sun)"/>
<g fill="{gold}">
  <path d="M313 302l4 19 19 4-19 4-4 19-4-19-19-4 19-4zm503 58 3 15 15 3-15 3-3 15-3-15-15-3 15-3z"/>
  <circle cx="445" cy="264" r="6"/><circle cx="758" cy="342" r="8"/>
</g>
<g stroke="{ink}" fill="none" stroke-width="3" stroke-linecap="round">
  <path d="M335 392q11-4 22 7 12-16 25-13m-69 27q9-3 17 5 8-12 19-10m27-44q8-2 15 5 9-10 17-9"/>
</g>
<path fill="{far}" d="M71 503L173 445 210 448 291 485 348 478 443 432 502 469 613 506 749 407 769 412 800 399 871 463 922 472 1014 437V715H71Z"/>
<path fill="{middle}" opacity=".81" d="M74 492L150 467 292 529 352 515 412 493 514 541 611 532 754 465 845 500 936 447 1015 483V722H74Z"/>
<path fill="{ink}" opacity=".78" d="M73 428L241 537 307 553 535 589 670 558 875 556 1002 465V712H73Z"/>
<path fill="{far}" d="M308 567L909 563 1100 717H92V603Z"/>
<g fill="none" stroke="{paper}" stroke-linecap="round" stroke-width="4" opacity=".92">
  <path d="M542 571h81m-125 8h89m-28 10h65m-92 12h59m-22 10h36m-120 18h102m-30 10h65m-90 15h56"/>
  <path d="M247 606h123m45-12h29m201 26h83m65-34h100" opacity=".38" stroke-width="2"/>
</g>
<path fill="{ink}" d="M75 524L243 571 365 587 437 617 296 636 451 653 741 691 825 662 710 635 779 610 725 599 890 566 1012 510V727H75Z"/>
</g>
<g text-anchor="middle">
  <text x="540" y="838" font-size="{title_size}" font-weight="bold">{esc(name)}</text>
  {quote_svg}
</g>
<g transform="translate({color_x},1234)">{color_svg}</g>
<path d="M235 1319H399M681 1319H845" fill="none" stroke="{middle}" stroke-width="2"/>
<text x="540" y="1330" font-size="31" text-anchor="middle">民俗与娱乐参考</text>
</g>
</svg>
"""

