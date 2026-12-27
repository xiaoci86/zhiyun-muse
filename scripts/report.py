"""按同一张日牌和同一天的既有资料排版。无网络、文件写入或抽牌。"""
import east
import life
import west
import reading

# 黄历原词和生活联想分开，未提供情境时不编造会面或工作。
LENSES = {
    "会亲友": ("联系", "给想念的人发个具体的小消息。", "聊一件共同经历过的小事，比问最近忙不忙更好接。"),
    "扫舍": ("整理", "把眼前最碍事的那一小块腾出来。", "只收拾伸手能碰到的地方，给下一件事留点空间。"),
    "出行": ("准备", "出门前，看看今天最容易落下什么。", "把随身要带的东西先放到一起，到了门口少折返一次。"),
    "交易": ("核对", "答应之前，给自己留一分钟核对细节。", "价格、数量和日期挨个看一眼，有疑问就先问清楚。"),
    "立券": ("说清", "口头说好的事，今天顺手写下来。", "把约定写成双方都看得懂的一句话。"),
    "修造": ("修补", "今天适合修一个忍了很久的小毛病。", "先改那个每次都让你多花一分钟的地方。"),
    "开市": ("试水", "把手里最小的一个成品拿给人看看。", "只问一个具体问题，听听对方卡在哪一步。"),
    "纳财": ("盘点", "翻一下上周的扣款记录。", "找出那笔差点没想起买了什么的账，再看看还用不用得上。"),
    "裁衣": ("合身", "今天给自己选一件活动起来最舒服的衣服。", "试着坐下、抬手，出门前就知道合不合适。"),
    "解除": ("减负", "把清单上已经不用做的一件事划掉。", "确认一下谁还在等这件事，再放心放下。"),
    "沐浴": ("缓一缓", "忙完一件事，先给自己倒杯水。", "把上一件事的窗口关上，再开始下一件。"),
    "安床": ("休整", "今天试着给手里的事定一个收尾时间。", "把明天的第一步写下来，今晚就少惦记一点。"),
    "读书": ("专注", "把收藏夹里那篇文章读完一页。", "合上文章，试着用自己的话复述最有用的一句。"),
}
BASIC = [
    ("留白", "今天的安排里，试着空出一刻钟。", "给路上、转场或一顿饭多留一点时间。"),
    ("收尾", "今天先把一件只差最后一步的事做完。", "从快完成的事情里挑最省力的那件，给它画个句号。"),
    ("看见", "留意一下，今天什么事情让你松了口气。", "记下那个瞬间，下次忙起来时也可以照着做。"),
    ("选择", "今天先给最想做的那件事留个位置。", "试着把它写在纸上，只定下眼前能做的一步。"),
    ("回音", "找出那条一直想回却还没回的消息。", "来不及长聊的话，先告诉对方什么时候方便。"),
    ("起步", "把一直在等有空再做的事，缩到五分钟。", "先开个头，走到下一个能停的地方就好。"),
    ("轻装", "今天少带一样最近没用过的东西。", "腾一点空间给路上偶然遇到的好东西。"),
]
ADVICE = {
    "work": ("先把最需要反馈的那一小段拿出来。", "让对方只挑一处看不懂的地方，今天先改这一处。"),
    "people": ("开口时，先说你亲眼看到的那件事。", "听完对方的原话，再决定要不要解释自己的意思。"),
    "spending": ("今天先把想买的东西留在购物车。", "想想明天具体在什么地方用它，想不出来就先放一放。"),
}
SCENES = [
    (("客户", "提案", "开会", "汇报"), "见面前，先想好最希望对方拍板的那一件事。", "开场先问清今天要定方向，还是要定日期。"),
    (("面试",), "给自己准备一个讲得清楚的小例子。", "把自己做的那一步和最后的变化分开说，别急着塞进所有经历。"),
    (("截图", "发帖", "写稿", "文章", "选题"), "今天先挑出最能说明问题的那份素材。", "发之前再看一眼，标题里有没有一句话超出了材料能证明的范围。"),
    (("出差", "航班", "赶车"), "出门前，把证件和车票放在最顺手的位置。", "确认出发站和到达站，再给换乘留几分钟。"),
    (("约会", "聚会"), "赴约前，想一件最近值得分享的小事。", "话说到一半也可以停一停，让对方接过话头。"),
]
NOTICE = ["先做小范围的尝试，给自己留个改主意的机会。", "别让路上多出来的小事挤掉正事。", "要是中途被打断，先记下回来从哪里接。", "不用把今天排到最后一分钟。"]
def lens(day, data, shift=0):
    found = [item for item in LENSES if item in data["yi"]]
    if found:
        key = found[shift % len(found)]
        return key, LENSES[key]
    return "", BASIC[(day.toordinal() + shift) % len(BASIC)]

# 色名沿用本命日干配色，随流日轮换具体搭法。只管没给衣柜、场合和天气时的备选。
_PAIRS = (
    ("衬衫配直筒裤", "衬衫敞开穿，里面加件打底"),
    ("针织背心叠穿衬衫", "针织上衣配长裤"),
    ("素色上衣配牛仔裤", "简洁内搭配开衫"),
    ("宽松衬衫配利落的下装", "短外套配直筒裤"),
    ("简洁上衣配休闲裤", "同色系上下装"),
    ("开衫配直筒长裤", "衬衫内搭素色上衣"),
)
_ACCENT = ("领口", "包带", "鞋袜", "配饰", "袖口")


def _personal_outfit(day, personal, prefs, color, forecast, alt):
    """优先采用实际条件。不取天气、不读用户存档，也不把示例单品说成已有衣物。"""
    items, scene = prefs["items"], prefs["scene"]
    avoid = [x.strip() for x in prefs["avoid"] if x.strip()]
    if items or scene or forecast:
        return life.outfit(items, forecast, scene, color, alt, avoid)
    offset = "木火土金水".index(personal["element"])
    k = (day.toordinal() + offset) % len(_PAIRS)
    options = (_PAIRS[k][int(alt)], _PAIRS[k][int(not alt)])
    outfit = next((line for line in options if not life._blocked(line, avoid)), "")
    if not outfit:
        return life.outfit([], None, "", color, alt, avoid)
    line = "如果手边有，试试" + outfit + "。"
    if color:
        spot = _ACCENT[(day.toordinal() + offset + int(alt)) % len(_ACCENT)]
        detail = f"{spot}可以用一点{color}点缀。"
        if not life._blocked(detail, avoid):
            line += detail
    return line


def _morning(instant, prefs, cal, view, attire, footer):
    day = instant.date()
    personal = cal["personal"]
    scene, focus = prefs["scene"], prefs["focus"]
    reading_day = reading.east_day(cal, focus)
    theme = reading_day["theme"]
    out = {"topic":theme, "day":str(day), "pending":False, "card":None, "source":None}
    scene_hint = next(((a,b) for terms,a,b in SCENES if any(t in scene for t in terms)), None)
    if view == "why":
        lines = [
            f"{day} · {prefs['tz']}　{cal['ganzhi']}日",
            personal["pillars"], personal["note"], reading_day["reason"],
            "十神与合冲是传统术语，只借来联想生活，不据此判断吉凶。",
        ]
        if scene_hint or focus:
            lines.append("具体例子优先采用你给的场合和关注点。")
        if prefs["outfit"] and prefs["color"]:
            lines.append(f"配色参考本命日干所属的{personal['element']}，衣柜、排除项和天气优先。")
        lines.extend([f"通用黄历 · {cal['lunar']}", "宜　"+"、".join(cal["yi"]),
                      "忌　"+"、".join(cal["ji"]), cal["note"]])
        out["text"] = "\n".join(lines)
        return out

    term = " · "+cal["term"] if cal["term"] else ""
    head = f"{day.month}月{day.day}日 · {cal['ganzhi']}日{term} · {reading_day['master']}日主"
    action, caution = reading_day["action"], reading_day["caution"]
    if scene_hint:
        if focus:
            caution = scene_hint[1]
        else:
            action = scene_hint[0]
    if prefs["short"] or prefs["tone"]=="direct":
        lines = [head, f"{theme} · {action}", "注意 · "+caution]
    else:
        if prefs["tone"]=="gentle":
            action += "按自己的节奏来就好。"
        elif prefs["tone"]=="light":
            action += "今天试一次就算数。"
        label = {"work":"事业", "people":"人际", "spending":"收支"}.get(focus, "今日运势")
        lines = [head, f"{label} · {theme}", action, "注意 · "+caution]
    if attire:
        lines.append("穿搭 · "+attire)
    if footer:
        lines.append(footer)
    out["text"] = "\n".join(lines)
    return out


def pack(instant, prefs, hand, forecast=None, alt=False, view="today", shift=0):
    day = instant.date()
    mode, scene, focus = prefs["mode"], prefs["scene"], prefs["focus"]
    eastern = mode in ("east","both")
    western = mode in ("west","both")
    if view == "moon":
        m = west.moon(instant)
        return {"text": f"{day} · {m['name']}（近似）\n{m['note']}", "moon": m}
    cal = east.reading(day, prefs.get("birth") if eastern else None)
    personal = cal["personal"]
    color = (personal or cal)["color"] if eastern and prefs["color"] else ""
    if color and life._blocked(color,prefs["avoid"]):
        color = ""
    attire = ""
    first_person = mode=="east" and personal is not None
    if first_person and prefs["outfit"] and view=="today":
        attire = _personal_outfit(day, personal, prefs, color, forecast, alt)
    elif view == "outfit" or prefs["outfit"]:
        attire = life.outfit(prefs["items"], forecast, scene, color, alt, prefs["avoid"])
    footer = ""
    if forecast and attire:
        stamp = forecast.get("checked_at","")[:16].replace("T"," ")
        chance = f" · 降水概率 {forecast['rain']}%" if forecast.get("rain") is not None else ""
        footer = f"{forecast['city']} · {forecast['date']} · {forecast['low']}～{forecast['high']}℃ · {forecast['summary']}{chance}\n{forecast['source']}" + (f" · 查询于 {stamp} UTC" if stamp else "")
    if view == "outfit":
        return {"text":"\n".join(v for v in (attire, footer) if v)}
    if first_person:
        return _morning(instant, prefs, cal, view, attire, footer)
    card = west.interpret(hand["card"]) if western and hand.get("card") else None
    pending = western and not card
    key, (theme, action, extra) = lens(day, cal, shift)
    note = NOTICE[(day.toordinal()+shift) % len(NOTICE)]
    # 只保留一件行动。优先采用用户明确提供的场景。
    scene_hint = next(((a,b) for terms,a,b in SCENES if any(t in scene for t in terms)), None)
    if card:
        face = card["name"] + " · " + card["direction"]
        action = card[focus] if focus else card["action"]
        extra, note = card["meaning"], card["caution"]
        if not eastern:
            theme = face
    elif focus:
        action, extra = ADVICE[focus]
    if scene_hint and not focus:
        action, note = scene_hint
        if not card:
            extra = ""
    if pending and not eastern:
        theme, action, extra, note = "今日选牌", "先想想今天最在意的一件事。", "", ""
    label = []
    if eastern:
        label.append((cal["term"] or cal["ganzhi"]+"日")+" · "+(cal["lunar"][5:] if card else theme))
    if card:
        label.append(face)
    if prefs["moon"] and western:
        label.append(west.moon(instant)["name"]+"（近似）")
    if prefs["tone"] == "gentle":
        note += "慢慢来，做一点也算数。"
    elif prefs["tone"] == "light":
        note += "剩下的，给明天的自己留点发挥空间。"
    elif prefs["tone"] == "direct":
        extra = ""
    origin = ""
    if eastern and key and not card and not focus and not scene_hint:
        origin = f"黄历有「{key}」，借它说说{theme}。"
    if card:
        origin += f"「{card['name']}」{card['direction']}提醒你，"
    if not card and not eastern:
        note = ""
    detail = (origin+extra if extra else "") + note
    if pending:
        detail += "\n〔左〕　〔中〕　〔右〕　选一张，回位置或数字就行。"
    if not attire and color and prefs["color"]:
        attire = ("个人参考色" if personal else "今日参考色")+" · "+color+"，用件手边的小配饰就好。"
    lead = f"{day.month} 月 {day.day} 日" + ("　"+" / ".join(label) if label else "")
    if prefs["short"]:
        text = "\n".join(s for s in (lead, action, ("选一张　左　中　右" if pending else attire or note)) if s)
    else:
        text = "\n".join(s for s in (lead,action,detail.strip(),attire) if s)
    if prefs.get("birth") and not prefs["short"] and not pending:
        text+="\n"+reading.personal_day(day,prefs,cal)
    if footer and (not prefs["short"] or not pending):
        text += "\n"+footer
    result = {"text":text, "topic":theme, "day":str(day), "pending":pending,
              "card":hand.get("card") if western else None, "source":hand.get("source") if western else None}
    if view == "why":
        why = [f"{day} · {prefs['tz']}"]
        if eastern:
            why += [cal["lunar"] + "　" + cal["ganzhi"] + "日", "宜　"+"、".join(cal["yi"]), "忌　"+"、".join(cal["ji"]),
                    cal["note"], ("结合日牌的建议属于生活联想。" if card else f"「{theme}」是生活联想，未列入原文的行动均为建议。")]
            if personal:
                why += [personal["pillars"], personal["note"], "参考色按本命日干属"+personal["element"]+"选取。"]
        if western and prefs.get("birth"):
            why += ["个人日数按公历出生月日和今天的年月日相加，反复加总各位至一位。"]
        if personal:
            why += ["取本命日干和当日日干所属五行，按同类、生出、克出、受克、受生作日常联想。"]
        if card:
            why += [hand["source"]+" · "+face, card["meaning"], card["caution"]]
        elif western:
            why += ["今天还没揭牌。可以回左、中、右。" if hand.get("options") else "今天还没抽牌。想代抽还是自己选？"]
        if scene:
            why += ["场合来自你本次提供的信息。"]
        if western and prefs["moon"]:
            why += [west.moon(instant)["note"]]
        result["text"] = "\n".join(why)
    return result

def public_fields(instant,prefs,hand):
    """从公开词库重建，不把个人色、场景和输入语句带到导出中。"""
    cal = east.reading(instant.date())
    _, (theme, quote, _) = lens(instant.date(),cal,hand.get("shift",0))
    if prefs["mode"] != "east":
        if not hand.get("card"):
            raise ValueError("请先揭开今天的牌。")
        c = west.interpret(hand["card"])
        theme,quote = c["name"] + " · " + c["direction"], c["action"]
    use_color=prefs["color"] and prefs["mode"]!="west" and not life._blocked(cal["color"],prefs["avoid"])
    return theme,quote,cal["color"] if use_color else ""
