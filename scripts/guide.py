"""知运的选路、个人解读与独立问卜。无写盘、无网络、无定时副作用。"""
from functools import lru_cache
import json
from pathlib import Path
import re
import east
from routine import check
import west
import reading
import romance

TOPICS = {"general":"初识自己", "work":"事业", "money":"财运", "love":"感情", "year":"流年"}
MODES = {"east":"东玄", "west":"西玄", "both":"东西合看"}
FOCUS = {"work":"work", "love":"people", "money":"spending", "general":"action"}
POSITIONS = ("现状","阻力","下一步")
START = """知运  ·  今天想从哪边看？

1  东玄　八字五行、求一支签
2  西玄　星座星盘、抽塔罗
3  东西合看　对照两边的解读

回数字，或直接说「我想求支事业签」。"""
ASK = {
    "east":"想排八字，还是先求一支签？",
    "west":"想看出生星盘，还是先抽塔罗？",
    "both":"想看两边怎么解读你，还是先看今天的综合日签？",
}

def welcome(arg):
    n=arg.get("choice")
    if n is None:
        return {"text":START, "next":"choose"}
    check(type(n) is int and 1<=n<=3,"可选 1 东玄、2 西玄、3 东西合看。")
    mode=tuple(MODES)[n-1]
    text=ASK[mode]+"\n\n想看个人盘，告诉我生日（公历或农历）、出生城市和大致几点。时间可以说「不知道」，昵称随意。这次先不保存。"
    text+="\n只想"+{"east":"求签","west":"抽牌","both":"看日签"}[mode]+"，直接说就好，不用填资料。"
    return {"mode":mode,"text":text,"next":"intent"}

def menu(p):
    mode=p["mode"]
    first={"east":"排八字  ·  求一签", "west":"看星盘  ·  抽塔罗", "both":"东西合看  ·  求签  ·  抽塔罗"}[mode]
    name=p["nickname"]+"，" if p["nickname"] else ""
    return {"mode":mode,"text":name+"今天想问哪件事？\n\n"+first+
            "\n看事业、财运、感情或流年\n看今日运势、注意事项和穿搭\n\n可以随时说「换流派」或「设置晨报」。"}

@lru_cache(maxsize=1)
def _cities():
    return json.loads(Path(__file__).with_name("vendor").joinpath("cities.json").read_text("utf8"))

def locate(name):
    check(isinstance(name,str) and name.strip() and len(name)<=48, "请提供城市名，不要提供街道或门牌。")
    key=name.strip().removesuffix("市")
    record=_cities().get(key)
    if record:
        return {"found":True,"tz":record[2],"text":f"{key} · {record[2]}。请确认记录的出生时间采用这个时区。"}
    return {"found":False,"text":"离线表未匹配。确认出生时区后仍可看盘，缺少城市坐标时略过上升星座。"}

def topic_of(arg):
    topic=arg.get("topic","general")
    check(isinstance(topic,str) and topic in TOPICS,"请选择综合、事业、财运、感情或流年。")
    return topic

# 两种象征各有自己的解释方式，只对照，不进行匹配打分。
E_HINT = {"木":"给新东西留出成长时间","火":"让别人看见你的热情","土":"先把承诺落在日程上",
          "金":"先把规则和边界说清楚","水":"先观察对方的反馈"}
W_HINT = {"火":"动手试一次","土":"看结果能否维持","风":"多和别人交换看法","水":"照顾心里的感受"}
COMBINE = {
    "general":"想一想上次你做了一个满意的决定，当时是哪一点帮了你？",
    "work":"用手上的一个任务试试。选今天更缺的那一点，做完再看效果。",
    "money":"拿最近一笔犹豫的开销作对照。你在意的是眼下的满足，还是之后会不会常用？",
    "love":"回想最近一次分歧。你希望对方先理解你的感受，还是先把约定说清楚？",
    "year":"给这一年选一件值得反复做的小事。一个月后，看看哪种做法更适合你。",
}

def compare(a,b,topic):
    sun=b["sun"].removesuffix("座")
    group=next((kind for kind,names in {"火":"白羊 狮子 射手","土":"金牛 处女 摩羯",
                    "风":"双子 天秤 水瓶","水":"巨蟹 天蝎 双鱼"}.items() if sun in names.split()),None)
    if not group:
        return "太阳星座还不能确定，先保留两份各自的解读。"
    return (f"日主属{a['element']}，可以试着{E_HINT[a['element']]}。"
            f"{b['sun']}是{group}象，另一个角度是{W_HINT[group]}。"+COMBINE[topic])

def profile(p,arg,day):
    import astro
    import orient
    mode=p["mode"]
    topic=topic_of(arg)
    check(p["birth"] is not None, "想看个人盘，请提供出生日期、历法和出生城市或时区。抽签或塔罗可直接开始。")
    birth=p["birth"]
    year=arg.get("year", day.year if topic=="year" else None)
    check(year is None or (type(year) is int and 1900<=year<=2100), "年份请用 1900 到 2100 之间的整数。")
    check(topic!="year" or year is not None,"请指定流年年份。")
    if year is not None:
        check(year>=east._birth_day(birth).year,"所问年份早于出生年份，请核对。")
    name=p["nickname"]+" · " if p["nickname"] else ""
    lines=[name+MODES[mode]+"  /  "+(f"{year} 年" if year else "")+TOPICS[topic]]
    result={"mode":mode, "topic":topic, "year":year}
    if mode!="west":
        result["east"]=a=orient.reading(birth,topic=topic,year=year)
        lines.append(a["text"])
    if mode!="east":
        coords=p["coords"]
        city=_cities().get(birth["place"].strip().removesuffix("市"))
        if coords is None and city and city[2]==birth["tz"]:
            coords=city[:2]
        result["west"]=b=astro.reading(birth,coords=coords,topic=topic,year=year)
        if year and topic!="year":
            year_info=astro.reading(birth,coords=coords,topic="year",year=year)
            b["personal_year"]=year_info["personal_year"]
            b["text"]+="\n"+year_info["theme"]
        lines.append("西方 · 出生简盘\n"+b["text"])
        if b.get("ascendant") and coords is not None and not p["coords"]:
            lines[-1]+="\n上升按城市代表点估算，临近换座时请核对。"
    if mode=="both":
        result["comparison"]=compare(a,b,topic)
        lines.append("放在一起看\n"+result["comparison"])
    result["text"]="\n\n".join(lines)
    return result

def lot(arg):
    import orient
    topic=topic_of(arg)
    n=arg.get("number")
    if n is not None:
        check(type(n) is int and 1<=n<=orient.LOT_COUNT, f"签号从 1 到 {orient.LOT_COUNT}。")
    return orient.lot(topic=topic,number=n)

def _cards(tokens,count):
    check(isinstance(tokens,list) and len(tokens)==count,"请使用本次选牌时的完整牌组。")
    rows=[west.interpret(t) for t in tokens]
    check(len({r["name"] for r in rows})==count,"同一牌阵中不能出现重复牌。")
    return rows

def spread(p,arg):
    """候选在第一次调用固定，后续只按序揭开，独立于日牌，无需保存。"""
    session=arg.get("session")
    phys=arg.get("physical")
    picks=arg.get("picks")
    auto=arg.get("auto",False)
    check(type(auto) is bool,"请确认代抽或手选。")
    if session is not None:
        check(isinstance(session,dict) and set(session)=={"count","options","topic"},"请带回原牌阵。")
        check(not auto and phys is None and picks is not None,"请按原牌阵选牌，勿同时代抽或输入实体牌。")
        check(all(k not in arg or arg[k]==session[k] for k in ("count","topic")), "请沿用原牌阵的张数和主题。")
    count=(session or arg).get("count",3)
    topic=topic_of(session or arg)
    check(topic in FOCUS,"流年请用个人盘。塔罗可选综合、事业、财运或感情。")
    check(type(count) is int and count in (1,3),"可以抽一张或三张。")
    size=3 if count==1 else 6
    if session is not None:
        pool=session["options"]
        _cards(pool,size)
        check(isinstance(picks,list) and len(picks)==count and all(type(i) is int and 1<=i<=size for i in picks)
              and len(set(picks))==count,f"请按顺序在 1～{size} 中选择 {count} 个不重复的编号。")
        tokens=[pool[i-1] for i in picks]
        source="自己选"
    elif picks is not None:
        raise ValueError("请先发牌，再带原牌阵选牌。")
    elif phys is not None:
        check(not auto and isinstance(phys,list) and len(phys)==count and all(isinstance(x,list) and len(x)==2 for x in phys),
              "请按顺序提供每张牌的牌名和正逆位。")
        tokens=[west.token_for(*x) for x in phys]
        source="本人录入"
    elif auto:
        tokens=west.draw(count,p["reversals"])
        source="代抽"
    else:
        return {"pending":True,"count":count,
                "session":{"options":west.draw(size,p["reversals"]),"count":count,"topic":topic},
                "text":("心里想好一个问题，选左、中、右其中一张。" if count==1 else
                        "心里想好一个问题。\n①　②　③\n④　⑤　⑥\n顺序代表现状、阻力、下一步。请选三个不同的数字，比如 4、1、6。")}
    rows=_cards(tokens,count)
    lines=[]
    for i,row in enumerate(rows):
        pos=POSITIONS[i] if count==3 else "此刻"
        field=("meaning","caution",FOCUS[topic])[i] if count==3 else FOCUS[topic]
        if field=="people":
            row["people"]=romance.advice(row["name"],row["direction"])
        row.update(position=pos, line=reading.obstacle(row,topic) if field=="caution" else row[field])
        sentence=row["line"] if count==3 else row["meaning"]+row["line"]
        lines.append(f"{pos}  ·  {row['name']} {row['direction']}\n{sentence}")
    return {"pending":False,"cards":rows,"source":source,"topic":topic,"count":count,"text":"\n\n".join(lines)}

def picture(arg):
    """图卡仅从内置签文与牌库构造。既不读取档案，也不接受私人文案。"""
    import panel
    kind=arg.get("kind","welcome")
    if kind=="welcome":
        return panel.svg(kind)
    if kind=="deck":
        return panel.svg(kind,{"count":arg.get("count",3)})
    if kind=="lots":
        check("number" in arg and arg["number"] is not None,"请使用已抽到的签号。")
        item=lot(arg)
        lines=[s for s in re.split(r"[，。；\n]",item["poem"]) if s.strip()]
        check(1<=len(lines)<=6 and all(len(s)<=15 for s in lines),"请核对签诗格式。")
        return panel.svg(kind,dict(number=item["number"],title=item["title"],lines=lines))
    if kind=="spread":
        x=arg.get("physical")
        check(isinstance(x,list),"请提供已经揭开的牌名和方向。")
        rows=spread({},dict(count=len(x),physical=x,topic=arg.get("topic","general")))["cards"]
        cards=[]
        for row in rows:
            line=row["line"].rstrip("。")
            if len(line)>13:
                line=row["meaning"].rstrip("。")
            if len(line)>13:
                line=row["position"]
            cards.append(dict(name=row["name"],direction=row["direction"],line=line))
        return panel.svg(kind,{"cards":cards})
    raise ValueError("请选择欢迎卡、牌背、签诗或已揭开的牌面。")
