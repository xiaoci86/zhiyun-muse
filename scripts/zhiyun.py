"""知运。标准输入只收 JSON，面向本人的私聊环境。"""
import argparse
import hashlib
import json
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import tempfile

import east
import guide
import natal
import orient
import life
import poster
import report
import routine as r
from routine import check
import west

VERSION=Path(__file__).resolve().parents[1].joinpath("VERSION").read_text(encoding="utf-8").strip()
WRITE={"save","trip","bind","pause","skip","forget-birth","clear","keep"}
PUBLIC={"intake","welcome","locate","lot","picture","pocket"}
PERSONAL={"profile","spread","consult","cycles","chart","portrait","menu"}
EXTRA=PUBLIC|PERSONAL
READ={"today","why","outfit","moon","share","preview"}

def weather(state, p, local, persistent):
    if not p["weather"]:
        return None
    city,day=p["city"],local.date()
    cache=state.get("forecast",{})
    if cache.get("city")==city and cache.get("day")==str(day) and 0<=local.timestamp()-cache["utc"]<10800:
        return cache["data"]
    try:
        f=life.weather(city,day,p["tz"])
    except (ValueError,OSError,TimeoutError):
        f=None
    if f and f.get("date")==str(day):
        if persistent:
            state["forecast"]={"city":city,"day":str(day),"utc":local.timestamp(),"data":f}
        return f
    return None

def hand_for(hand, p, arg):
    choice=arg.get("pick")
    given=arg.get("physical")
    check(choice is None or given is None,"手选和录入实体牌请二选一。")
    if hand.get("card"):
        if given or choice:
            raise ValueError("今天的牌已揭开，可用另问功能，不会换掉日牌。")
        return
    if given is not None:
        check(isinstance(given,list) and len(given)==2,"请提供实体牌名及方向。")
        hand.pop("options",None)
        hand.update(card=west.token_for(*given),source="本人录入")
    elif hand.get("options") or p["draw"]=="manual":
        if not hand.get("options"):
            hand["options"]=west.draw(3,p["reversals"])
        if choice is not None:
            check(type(choice)==int and choice in (1,2,3),"选左、中、右，或输入 1、2、3。")
            hand.update(card=hand.pop("options")[choice-1],source="本人选牌")
    else:
        check(choice is None,"先选择手抽，再从左、中、右选一张。")
        hand.update(card=west.draw(1,p["reversals"])[0],source="代抽")

def overview(s,now):
    p=s.get("prefs",{})
    job=s.get("job")
    return dict(version=VERSION,saved=sorted(p.keys()),notes=len(s.get("notes",[])),
                temporary=sorted(s.get("trips",{})), daily=s.get("daily",{}).get("date"),
                generated=sorted(s.get("issued",{})),local_binding=job,
                next=r.next_due(now,job,s) if job else None,
                message="仅显示本机状态。定时任务、聊天送达和设备提醒需分别核对。")

def execute(s,cmd,arg,now,*,confirmed=False,token=None,with_card=False):
    check(cmd in READ|WRITE|EXTRA|{"show","plan","ask","dispatch","notes"},"无法识别此操作。")
    check(isinstance(arg,dict),"参数请使用 JSON 对象。")
    if cmd in WRITE:
        check(confirmed,"请先取得本人对这项操作的明确同意。")
    if cmd=="intake":
        return natal.intake(arg,guide.locate)
    if cmd=="welcome":
        return guide.welcome(arg)
    if cmd=="locate":
        return guide.locate(arg.get("place"))
    if cmd=="lot":
        return guide.lot(arg)
    if cmd=="picture":
        return {"svg":guide.picture(arg)}
    if cmd=="pocket":
        import pocket
        return {"html":pocket.render()}
    if cmd=="preview" or (cmd in PERSONAL and arg.get("guest") is True):
        s={}
    guest="prefs" not in s
    if cmd=="clear":
        check(not s.get("job"),"请先取消并核对宿主任务，再解除本机绑定。")
        s.clear()
        return {"message":"知运档案已清空。未删除宿主记录、聊天或导出文件。"}
    if cmd=="pause":
        s.pop("job",None)
        return {"message":"本机已停止生成主动晨报。请另核对宿主任务已取消。"}
    if cmd=="forget-birth":
        if "prefs" in s:
            s["prefs"].pop("birth",None)
            s["prefs"].pop("coords",None)
            s["prefs"].pop("direction",None)
            s.pop("topics",None)
        return {"message":"知运未保留生辰或命盘。已保存的摘句及聊天记录请单独检查。"}
    if cmd=="save":
        check("scene" not in arg,"场合请只用于当次或指定日期。")
        old=s.get("prefs",{})
        patch=arg.copy()
        if "birth" in patch:
            s.pop("topics",None)
            patch.setdefault("coords",None)
            patch.setdefault("direction","")
        if patch.get("city",old.get("city",""))!=old.get("city","") and "weather" not in patch:
            patch["weather"]=False
        if "weather" in patch or "city" in patch:
            s.pop("forecast",None)
        p=r.prefs(old,patch)
        check(not s.get("job") or p["tz"]==s["job"]["tz"],"请先停用原时区的定时绑定，再切换时区。")
        if not p["history"]:
            s.pop("topics",None)
        if patch.get("weather") is False:
            for data in s.get("trips",{}).values():
                data["weather"]=False
        s["prefs"]=old|patch
        for key in ("coords","nickname","direction"):
            if not p[key]:
                s["prefs"].pop(key,None)
        if p.get("birth") is None:
            s["prefs"].pop("birth",None)
        if "tz" in patch and "tz" in old and p["tz"]!=old["tz"]:
            s.pop("forecast",None)
        return overview(s,now)
    raw=arg.get("use",{})
    check(isinstance(raw,dict),"请用 use 传递本次设置。")
    if not guest:
        check("tz" not in raw,"临时换天气地点用 city。更换报时时区需要单独确认。")
        check("history" not in raw,"保留近期主题需要单独确认保存。")
    if "birth" in raw:
        raw={"coords":None,"direction":""}|raw
    # 旧版曾把默认合看写入档案。只认本次明确请求，保留旧设置和当日手选牌以便按需回看。
    if cmd!="trip":
        raw={"mode":"east"}|raw
    # dispatch 拒绝任何用户参数，读取旧版行程时也用东玄。
    base=r.prefs(s.get("prefs",{}),raw)
    local=now.astimezone(east.get_zone(base["tz"]))
    day=local.date()
    d=str(day)
    if cmd=="portrait":
        return {"svg":natal.diagram(base["birth"])}
    if cmd in ("cycles","consult"):
        check(base["birth"] is not None,"先排八字。请告诉我生日、历法、出生城市和大概几点。时间不详也可以。")
        y=arg.get("year")
        if y is not None:
            check(type(y) is int and east._birth_day(base["birth"]).year<=y<=2100,
                  "请核对查询年份，不能早于出生年份或晚于 2100 年。")
        if cmd=="cycles":
            import cycles
            scope=arg.get("scope","cycles")
            check(scope in ("annual","cycles"),"请确认看大运还是只看流年。")
            if scope=="annual":
                return cycles.reading(base["birth"],as_of=now,year=y,topic=guide.topic_of(arg),annual_only=True)
            direction=arg.get("direction")
            if "direction" not in arg and "gender" not in arg:
                direction=base["direction"] or None
            return cycles.reading(base["birth"],as_of=now,gender=arg.get("gender"),
                                  direction=direction,year=y,topic=guide.topic_of(arg))
        matter=arg.get("matter")
        check(isinstance(matter,str) and matter in natal.MATTERS,"请选择与问题匹配的情境，或直接看个人盘。")
        topic=natal.MATTERS[matter][0]
        answer=natal.consult(arg,orient.reading(base["birth"],topic=topic,year=y))
        if y and base["direction"]:
            import cycles
            timeline=cycles.reading(base["birth"],as_of=now,direction=base["direction"],year=y,topic=topic)
            answer["periods"]=timeline["selected"]
            answer["need"]=timeline["need"]
            answer["timing"]=timeline["text"]
        return answer
    if cmd=="menu":
        return guide.menu(base)
    if cmd=="profile":
        if base["birth"] and base["mode"]=="east" and arg.get("topic")=="year" and "year" not in arg:
            import cycles
            current=cycles.reading(base["birth"],as_of=now,annual_only=True)["annual"]
            arg=arg|{"year":current["year"]}
        return guide.profile(base,arg,day)
    if cmd=="spread":
        return guide.spread(base,arg)
    r.clean(s,day)
    if cmd=="show":
        out=overview(s,now)
        if arg.get("details") is True:
            out["prefs"]=s.get("prefs",{})
        return out
    if cmd=="notes":
        return {"notes":s.get("notes",[])}
    if cmd=="keep":
        line=arg.get("line")
        check(r.words(line,100) and line.strip(),"只保存本人选定的短句，限 100 字。")
        notes=s.setdefault("notes",[])
        if not notes or notes[-1]!=[d,line]:
            notes.append([d,line])
        s["notes"]=notes[-50:]
        return {"message":"短句已保存，仅留最近 50 条。"}
    if cmd=="chart":
        check(base["birth"] is not None,"请先选择只用本次或确认已保存的生辰。")
        return east.reading(day,base["birth"])["personal"]
    if cmd=="ask":
        x=arg.get("physical")
        if x is not None:
            check(isinstance(x,list) and len(x)==2,"需要牌名和方向。")
            key=west.token_for(*x)
        else:
            key=west.draw(1,base["reversals"])[0]
        return {"separate":True,"card":key,"reading":west.interpret(key)}
    if cmd=="trip":
        when=date.fromisoformat(arg.get("date",""))
        check(day<=when<=day+timedelta(days=365),"临时情境请选择今天起一年内的日期。")
        check(not guest and not set(raw)-r.TRANSIENT,"需有已授权偏好。临时安排不能更改生辰、抽牌方式和时区。")
        if "city" in raw and "weather" not in raw:
            raw["weather"]=False
        if raw:
            trips=s.setdefault("trips",{})
            previous=trips.get(str(when),{})
            updated=previous|raw
            if "avoid" in raw:
                updated["avoid"]=list(dict.fromkeys(previous.get("avoid",[])+raw["avoid"]))
            r.prefs(s["prefs"],updated)
            trips[str(when)]=updated
        else:
            s.get("trips",{}).pop(str(when),None)
        s.pop("forecast",None)
        return {"date":str(when),"fields":sorted(raw)}
    if cmd in ("plan","bind"):
        check(not guest and "tz" in s["prefs"],"请先确认保存报时时区。")
        binding=arg.get("binding")
        settings=r.plan({k:v for k,v in arg.items() if k!="binding"},base["tz"])
        next_time=r.next_due(now,settings,s)
        if cmd=="plan":
            existing=s.get("job")
            return {"planned":settings,"personalized":bool(base["birth"]),"day_card":bool(base["birth"] and base["day_card"]),"outfit":base["outfit"],"mode":"east","next":next_time,"binding":existing["binding"] if existing else secrets.token_hex(8),
                    "existing":existing,"message":"这是预览。尚未创建或修改宿主任务。"}
        check(isinstance(binding,str) and re.fullmatch("[0-9a-f]{16}",binding),"请传回预览中的任务标识。")
        check(not s.get("job") or s["job"]["binding"]==binding,"已有一个绑定。请核对原任务，不要新建第二个。")
        s["job"]=settings|{"binding":binding}
        return overview(s,now)
    if cmd=="skip":
        check(s.get("job"),"目前无已绑定任务。")
        when=date.fromisoformat(arg.get("date",""))
        check(day<=when<=day+timedelta(days=365),"请指定一年内的日期。")
        s.setdefault("skips",{})[str(when)]=True
        return overview(s,now)
    if cmd=="dispatch":
        check(not arg,"定时任务只传绑定编号。")
        reason=r.gate(local,s,token)
        if reason:
            return {"send":False,"reason":reason}
    temp=s.get("trips",{}).get(d,{})
    patch=temp|raw
    if "avoid" in patch:
        patch["avoid"]=list(dict.fromkeys(s.get("prefs",{}).get("avoid",[])+temp.get("avoid",[])+raw.get("avoid",[])))
    if "city" in raw and "weather" not in raw:
        patch["weather"]=False
    p=r.prefs(s.get("prefs",{}),patch)
    view=arg.get("view","today") if cmd=="preview" else "today" if cmd=="dispatch" else cmd
    check(view in ("today","why","share","moon","outfit"),"无法识别的查看方式。")
    daily=s.get("daily",{"date":d})
    if guest and arg.get("session"):
        carry=arg["session"]
        check(isinstance(carry,dict) and carry.get("date")==d,"请使用当天的访客牌。")
        daily={"date":d}
        if "card" in carry:
            west.interpret(carry["card"])
            daily.update(card=carry["card"],source="本次会话")
        elif "options" in carry:
            opts=carry["options"]
            check(isinstance(opts,list) and len(opts)==3 and len({west.interpret(k)["name"] for k in opts})==3,"请重试选牌。")
            daily["options"]=opts
    if view=="share":
        fields=report.public_fields(local,p,daily)
        return {"svg":poster.svg(*fields,d if arg.get("date") is True else ""),"quote":fields[1]}
    if with_card and view=="today" and cmd!="dispatch":
        check(p["mode"]=="east" and p["birth"],"个人日签需要八字，请先提供本次生辰或使用已存资料。")
        check(p["day_card"],"已关闭个人日签图片。本次需要可在 use 中开启 day_card。")
    if view=="today" and p["mode"]!="east":
        hand_for(daily,p,arg)
        if not guest:
            s["daily"]=daily
    want_weather=p["weather"] and (view=="outfit" or (view=="today" and p["outfit"]))
    if view=="today" and p["short"] and p["mode"]!="east" and not daily.get("card"):
        want_weather=False
    cacheable=not guest and "city" not in raw and "weather" not in raw
    forecast=weather(s,p,local,cacheable) if want_weather else None
    shift=daily.get("shift",0)
    if p["history"] and p["mode"]!="west" and view=="today" and "shift" not in daily:
        past=set(t for k,t in s.get("topics",{}).items() if k!=d)
        cal=east.reading(day)
        shift=next((i for i in range(3) if report.lens(day,cal,i)[1][0] not in past),0)
        if not guest:
            daily["shift"]=shift
            s["daily"]=daily
    out=report.pack(local,p,daily,forecast, bool(arg.get("alt")),view,shift,with_card=with_card or cmd=="dispatch")
    if want_weather and not forecast:
        if "svg" in out:
            out["caption"]=(out.get("caption","")+"\n本次没查到可靠天气，搭配未用预报。").strip()
        out["text"]+="\n本次没查到可靠天气，搭配未用预报。"
    if not guest and p["history"] and out.get("topic") and view=="today":
        s.setdefault("topics",{})[d]=out["topic"]
    if cmd=="dispatch":
        s.setdefault("issued",{})[d]=local.isoformat(timespec="seconds")
        msg={"send":True,"text":out["text"],"generated_at":s["issued"][d]}
        if "svg" in out:
            msg.update(svg=out["svg"],caption=out.get("caption",""))
        return msg
    if guest and ("card" in daily or "options" in daily):
        out["session"]=daily
    return out

def doctor():
    with tempfile.TemporaryDirectory(prefix="zhiyun-check-") as td:
        root=Path(td)
        t=datetime(2026,6,1,0,0,tzinfo=timezone.utc)
        with r.store(root) as s:
            execute(s,"save",{"mode":"both","tz":"Asia/Shanghai","items":["橙色围巾"],"outfit":True},t,confirmed=True)
            q=execute(s,"today",{"use":{"mode":"both"}},t)
        with r.store(root) as s:
            q2=execute(s,"today",{"use":{"mode":"both"}},t)
            check(q["card"] and q2["card"]==q["card"] and "橙色围巾" in q["text"],"重读失败。")
            check("橙色围巾" not in execute(s,"share",{},t)["svg"],"卡片过滤失败。")
            check(len(west._deck())==78 and west.moon(t)["name"],"牌数/月相异常。")
            check(east.reading(date(2024,2,10))["lunar"].endswith("正月初一"),"历法检查失败。")
        check(execute(s,"welcome",{},t)["next"]=="birth","引导异常。")
        b=dict(date="1990-05-15",calendar="solar",place="杭州",time="14:30",tz="Asia/Shanghai")
        sample=execute(s,"intake",{"birth":b},t)
        check(sample["east"]["stem"]=="庚" and sample["saved"] is False,"排盘异常。")
        signed=execute({},"preview",{"use":{"birth":b}},t,with_card=True)
        check(all(w in signed["svg"] and w in signed["text"] for w in
                  ("庚金日主","财运","事业运","感情运","宜","忌","幸运色","穿搭")),"个人日签异常。")
        check("杭州" not in signed["svg"] and "橙色围巾" not in signed["svg"],"日签隐私检查失败。")
        check("svg" in execute(s,"portrait",{"guest":True,"use":{"birth":b}},t)["svg"],"四柱图异常。")
        check(execute(s,"cycles",{"guest":True,"use":{"birth":b},"direction":"forward",
                                  "year":2027},t)["periods"],"排运异常。")
        profile=execute(s,"profile",{"guest":True,"use":{"birth":b,"mode":"both"}},t)
        check(profile["east"]["element"] and profile["west"]["sun"]=="金牛座" and
              profile["west"]["ascendant"]=="处女座","合看异常。")
        check("svg" in guide.picture({"kind":"lots","number":1}),"签诗图异常。")
        check(len(execute(s,"spread",{"auto":True},t)["cards"])==3,"牌阵异常。")
        check("知运" in execute(s,"pocket",{},t)["html"],"离线版异常。")
    return {"ok":True,"version":VERSION,"checks":["初次排盘","八字日签图文","四柱图","大运流年","主动合看","签诗图","三张牌阵","随身签","临时档案写入重读","农历","78 张牌双向","同日同牌","月相","穿搭","分享过滤"],
            "not_checked":["宿主持久目录","天气联网","Muse 定时和通知"]}

def _retire(root, record):
    """只移除自己登记且内容未改的上一张，保留用户另存或编辑的图。"""
    if not isinstance(record,dict) or not re.fullmatch(r"zy-day-[a-z0-9_]{8,32}\.svg",str(record.get("file"))):
        return
    path=root/record["file"]
    try:
        if (not path.is_symlink() and path.is_file() and path.stat().st_size<500000
                and hashlib.sha256(path.read_bytes()).hexdigest()==record.get("sha256")):
            path.unlink()
    except OSError:
        pass


def _attach(state,root,msg):
    """在档案锁内落地一份图片。无附件能力时 text 仍可直接投递。"""
    graphic=msg.pop("svg",None)
    previous=state.pop("rendered",None)
    _retire(root,previous)
    if graphic is None:
        return
    data=graphic.encode("utf-8")
    name=None
    try:
        with tempfile.NamedTemporaryFile(mode="wb",prefix="zy-day-",suffix=".svg",dir=root,delete=False) as f:
            name=Path(f.name)
            f.write(data)
        msg["attachment"]=str(name.resolve())
        state["rendered"]={"file":name.name,"sha256":hashlib.sha256(data).hexdigest()}
    except OSError:
        msg.pop("caption",None)
        if name is not None:
            try:
                name.unlink(missing_ok=True)
            except OSError:
                pass


def main():
    for stream in (sys.stdin,sys.stdout,sys.stderr):
        if hasattr(stream,"reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser=argparse.ArgumentParser(description="知运 · 八字与个人日运",allow_abbrev=False)
    parser.add_argument("cmd",choices=sorted(READ|WRITE|EXTRA|{"show","notes","plan","dispatch","doctor","ask"}))
    parser.add_argument("--json",action="store_true",help="从标准输入读取一个 JSON 对象")
    parser.add_argument("--confirm",action="store_true")
    parser.add_argument("--binding")
    parser.add_argument("--svg",action="store_true",help="仅输出 SVG 源文")
    parser.add_argument("--html",action="store_true",help="输出可独立使用的随身签")
    args=parser.parse_args()
    try:
        arg=json.loads(sys.stdin.read(32769)) if args.json else {}
        check(isinstance(arg,dict),"参数应为 JSON 对象。")
        check(not args.html or args.cmd=="pocket","仅随身签支持 HTML。")
        check(not args.svg or args.cmd in ("picture","share","portrait","today") or (args.cmd=="preview" and arg.get("view","today") in ("today","share")),
              "仅图卡命令支持 SVG 输出。")
        check(not args.binding or args.cmd=="dispatch","只有定时发送接受绑定编号。")
        check(args.cmd!="dispatch" or (args.binding and not args.json),"定时发送只使用绑定编号。")
        check(args.cmd not in WRITE or args.confirm,"请取得本人的明确同意。")
        if args.cmd=="doctor":
            out=doctor()
        elif args.cmd=="preview" or args.cmd in PUBLIC or (
                args.cmd in PERSONAL and arg.get("guest") is True) or (args.cmd not in WRITE and not (r.directory()/"zhiyun-v1.sqlite3").exists()):
            out=execute({},args.cmd,arg,datetime.now(timezone.utc),token=args.binding,with_card=args.svg)
        else:
            with r.store(r.directory()) as s:
                prev=s.get("rendered")
                out=execute(s,args.cmd,arg,datetime.now(timezone.utc),confirmed=args.confirm,
                            with_card=args.svg,token=args.binding)
                if args.cmd in ("clear","forget-birth","pause") or (
                        args.cmd=="save" and ("birth" in arg or arg.get("day_card") is False)):
                    _retire(r.directory(),prev)
                    s.pop("rendered",None)
                if args.cmd=="dispatch" and out.get("send"):
                    _attach(s,r.directory(),out)
        if args.html:
            print(out["html"])
        elif args.svg:
            check("svg" in out,out.get("image_error","仅图卡命令支持 SVG 输出。"))
            print(out["svg"])
        else:
            print(json.dumps(out,ensure_ascii=False))
        return 0
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,IndexError,OSError,sqlite3.Error) as exc:
        message=str(exc) if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError) and any('\u4e00'<=ch<='\u9fff' for ch in str(exc)) else "请核对输入格式、安装文件及私人目录的读写权限。"
        print(json.dumps({"error":message,"send":False},ensure_ascii=False))
        return 1

if __name__=="__main__":
    sys.exit(main())
