"""知运初见、私人四柱卡和问事。无存档、无网络，问题由对话层就地理解。"""
import east
import orient
from routine import check, prefs
from vendor.lunar_python.util import LunarUtil

INTRO = """知运 · 先排一张你的八字

告诉我生日（公历还是农历）、出生城市和当地大概几点。记不清时辰就说「不知道」。
例如「公历 1990 年 5 月 15 日，杭州，下午两点半」。

我会先排出能确定的柱，讲讲日主和月令。这次先不保存。"""

# 这些文字是对照生活的民俗联想，不能从一个十神推断旺衰或事情的结果。
LENS = {
    "比肩":("自主","跟人一起做事时，你可能更喜欢各自拿下一块，再碰头对答案。","哪些决定想自己做主"),
    "劫财":("分工","你可能很乐意跟熟人一起开个头，谈到彼此该出几分力时反而不好开口。","哪些事需要提前分清彼此的责任"),
    "食神":("打磨","没人催的时候，你也许更愿意把一件小事慢慢做出自己的味道。","怎样给自己留出不被打断的时间"),
    "伤官":("表达","一眼看出老办法哪里别扭时，你可能还没等人讲完就有了改法。","怎么让对方听懂你想改什么"),
    "偏财":("机会","新机会一多，你可能先被有趣的部分吸引，晚一点才想到要挪开什么。","新机会会挤掉哪件原来的事"),
    "正财":("积累","比起一句笼统的承诺，能否看得见每一步的进展，也许更能让你安心。","什么结果能被双方核对"),
    "七杀":("临场取舍","遇到时间很紧的事，你也许习惯先顶上去，忙过头才发觉少找了一个帮手。","碰到突发情况时谁可以分担"),
    "正官":("约定","面对新的安排，你也许想先弄清谁拍板、怎样才算做到了。","哪些约定还只停留在口头"),
    "偏印":("换个角度","别人顺着步骤往下走时，你也许更想先看看有没有另一条路。","还有没有成本更小的试法"),
    "正印":("支持","遇到拿不准的问题，你也许很看重一个熟悉你的人讲过的经验。","谁的经验真的适合眼下的处境"),
}

# 只传场景代号，无须把用户原问题写进命令或档案。
MATTERS = {
    "job":("work","换工作","把新旧岗位各自最普通的一个工作日写出来。哪种日子你愿意连过三个月？","面试时问清新岗位前三个月要交出什么，向谁汇报。"),
    "interview":("work","面试","准备一段自己真正做过的事，讲清当时哪一步最难、你做了什么。","把最想核实的岗位条件写成一句能让对方举例的问题。"),
    "raise":("work","谈加薪","把新承担的职责和可核对的成果放在一起，先确认谁来评估。","如果暂时不能调薪，可以问清下一次评估时间和标准。"),
    "project":("work","推进项目","先让拍板的人选一个最重要的验收结果，避免团队各自理解。","发一个能讨论的样稿，只问对方最想改哪一处。"),
    "partner":("work","合作","先试着一起交付一件小事，看看沟通和收尾是否顺畅。","开工前把谁负责交付、谁验收、修改几次写下来。"),
    "study":("general","学习备考","翻一遍上次的错题，分清卡在理解、记忆还是时间分配。","选最常错的一类，限时做一题，做完用自己的话讲一遍。"),
    "move":("general","搬家","挑一个工作日，按真实的通勤时间去走一遍。","把新住处能改善的一件事和要额外承担的一件事写在一起。"),
    "income":("money","收入与回款","把已经到账、约定了日期、还在商量的三类收入分开看。","选一笔最没把握的款项，向对方确认验收条件和时间。"),
    "spending":("money","开销","挑出最近一次买完就闲置的东西，回想当时是什么让你下单。","把这次预计会使用的场景说具体，再核对总价。"),
    "dating":("love","相处与缘分","留意彼此是否愿意把「改天见」落实为具体日期。","发一次具体又可以婉拒的邀请，给对方留出回答的空间。"),
    "talk":("love","沟通","把「你总是」换成一件最近发生的小事，再说自己的感受。","先问对方现在有没有精力聊十分钟，两人各说一个愿望。"),
    "reconnect":("love","重新联系","先分清自己是想道歉、问候，还是想重新开始。","如果对方明确希望不再联系，就尊重这个界限。"),
}


def intake(arg, lookup):
    """在纯访客上下文做最少追问，不以假数据补齐生日。"""
    b=arg.get("birth",{})
    check(isinstance(b,dict),"请提供个人出生资料。")
    b=dict(b)
    check(not b.keys()-{"date","calendar","leap","time","place","tz"},"请只给排盘所需的出生信息。")
    missing=[]
    if not b.get("date"):
        missing.append(("date","生日的年、月、日"))
    if not b.get("calendar"):
        missing.append(("calendar","公历还是农历"))
    if b.get("calendar")=="lunar" and "leap" not in b:
        missing.append(("leap","是否为闰月"))
    if not b.get("place") and not b.get("tz"):
        missing.append(("place","出生城市或当时采用的时区"))
    elif not b.get("tz"):
        entry=lookup(b["place"])
        if not entry["found"] or entry["tz"]=="Asia/Urumqi":
            missing.append(("tz","当地记录用的时区（如北京时间）"))
        else:
            b["tz"]=entry["tz"]
    elif not b.get("place"):
        b["place"]="仅确认时区"
    if "time" not in b:
        missing.append(("time","出生时间（不知道也可以）"))
    if missing:
        return {"next":"birth","need":[k for k,_ in missing],
                "text":INTRO if not b else "再告诉我"+"、".join(v for _,v in missing)+"。"}
    p=prefs({},{"birth":b,"nickname":arg.get("nickname","")})
    a=orient.reading(b)
    text=first(a,p["nickname"])
    # 用于本人核对，归一化后的 birth 只交还本轮，不写数据库。
    return {"next":"review","mode":"east","birth":b,"east":a,
            "review":f"公历 {a['solar_date']} · {b.get('time') or '时辰未知'} · {b['tz']}",
            "text":text,"saved":False}


def layout(a):
    parts={item[0]:item[2:] for item in a["pillars"].split("、")}
    return [parts.get(k,"") for k in "年月日时"]


def diagram(birth):
    import panel
    check(birth is not None,"请先提供生辰，再生成本人私聊的四柱图。")
    a=east._personal(birth)
    return panel.svg("chart",{"pillars":layout(a),"element":a["element"]})


def evidence(a,topic):
    # 关系话题按日支本气，其余取月令本气。交节不定时优先保留确定的内容。
    at=2 if topic=="love" else 1
    pillar=layout(a)[at]
    if not pillar:
        return None
    branch=pillar[-1]
    hidden=LunarUtil.ZHI_HIDE_GAN[branch]
    relation=LunarUtil.SHI_SHEN[a["stem"]+hidden[0]]
    title,example,angle=LENS[relation]
    where="日支" if at==2 else "月令"
    return dict(branch=branch,hidden=hidden,relation=relation,title=title,example=example,angle=angle,
                reason=f"{where}为{branch}，本气{hidden[0]}对{a['stem']}{a['element']}日主为「{relation}」")


def first(a,nickname=""):
    arr=layout(a)
    line="　".join(k+"柱 "+(v or "待定") for k,v in zip("年月日时",arr))
    title=(nickname+" · " if nickname else "")+"八字初读"
    notes=a["note"].split("按出生地民用时")[0].strip("；").replace("；","。")
    lens=evidence(a,"general")
    body=[title,line]
    if notes:
        body.append(notes+"。")
    body.append(f"\n你的日主是{a['stem']}{a['element']}，传统取象像{a['theme']}。{a['portrait']}")
    if lens:
        body.append(f"{lens['reason']}。说到{lens['title']}，{lens['example']}")
    body.append("\n想先问哪件事？可以直接讲，也可以看大运、流年或今天的运势。")
    return "\n".join(body)


def consult(arg,a):
    """问题的原话始终只在 Muse 会话中，按用户确认的具体场景选择例子。"""
    case=arg.get("matter")
    check(isinstance(case,str) and case in MATTERS,"请选择已支持的具体情境，其他问题可结合个人盘解读。")
    topic,title,lead,action=MATTERS[case]
    lens=evidence(a,topic)
    if lens:
        clue=f"{lens['reason']}。借这个角度，值得留意的是{lens['angle']}。"
    else:
        clue=f"月柱还不能确定。只看日主{a['stem']}{a['element']}，{a['portrait']}"
    annual=a.get("annual")
    lines=[title+" · "+lead,clue]
    if annual:
        lines.append(f"{annual['year']} 年立春起为{annual['ganzhi']}年，年干对日主为{annual['relation']}，可留意「{annual['theme']}」。")
    lines.append(action)
    return {"topic":topic,"matter":case,"evidence":lens,"annual":annual,"text":"\n".join(lines)}
