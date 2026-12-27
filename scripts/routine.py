"""本地单用户档案与宿主定时任务的生成门。这里不注册系统任务，不向外发送消息。"""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json
import os
import re
import sqlite3
import east

DEFAULT = dict(tz="Asia/Shanghai",mode="east",draw="auto",reversals=True,tone="natural",
               focus="",short=False,day_card=True,moon=False,color=True,outfit=True,scene="",city="",
               weather=False,items=[],avoid=[],history=False,birth=None,nickname="",coords=None,direction="")
CHOICES = dict(direction=("","forward","backward"),mode=("east","west","both"), draw=("auto","manual"),
               tone=("natural","direct","gentle","light"),focus=("","work","people","spending"))
TRANSIENT = {"scene","items","avoid","city","weather","focus","outfit","color","tone","short","mode","moon"}
def check(test, message):
    if not test:
        raise ValueError(message)

def words(s,n=48):
    return isinstance(s,str) and len(s)<=n and s.isprintable()

def prefs(base, patch):
    check(isinstance(patch,dict) and not set(patch)-DEFAULT.keys(),"有未识别的设置，请核对。")
    p=DEFAULT | base | patch
    for k,v in DEFAULT.items():
        if k not in ("birth","coords"):
            check(type(p[k]) is type(v),"设置类型不正确，请核对 "+k)
    for k,options in CHOICES.items():
        check(p[k] in options,"请核对 "+k+" 选项。")
    east.get_zone(p["tz"])
    check(words(p["city"]) and words(p["scene"],100),"请用简短的城市和场合，不含换行。")
    for k in ("items","avoid"):
        check(len(p[k])<=32 and all(words(item,32) and item.strip() for item in p[k]),"单品或排除项过多或过长。")
    check(not p["weather"] or p["city"].strip(),"查询天气还需要城市。")
    check(words(p["nickname"],16) and (not p["nickname"] or p["nickname"].strip()),
          "昵称可留空，最多 16 个字。")
    b=p["birth"]
    check(not p["direction"] or b is not None,"排运方向只随本人出生资料保留。")
    xy=p["coords"]
    if xy is not None:
        check(b is not None and isinstance(xy,list) and len(xy)==2 and
              all(type(n) in (float,int) and -lim<=n<=lim for n,lim in zip(xy,(90,180))),
              "排上升需同时提供出生资料以及城市纬度、经度。")
    if b is not None:
        check(isinstance(b,dict) and not b.keys()-{"date","calendar","leap","time","place","tz"} and
              all(words(v) for k,v in b.items() if k!="leap") and type(b.get("leap",False)) is bool,
              "出生资料仅需历法、日期、时段、出生城市及时区，农历需注明闰月。")
        east.validate_birth(b)
    return p

def directory():
    return Path(os.environ.get("ZHIYUN_HOME") or Path.home()/".local"/"share"/"zhiyun")

@contextmanager
def store(root):
    root.mkdir(mode=0o700, parents=True,exist_ok=True)
    path=root/"zhiyun-v1.sqlite3"
    check(not path.is_symlink() and not root.is_symlink(),"请使用本人的独立档案目录。")
    db=sqlite3.connect(path, timeout=35, isolation_level=None)
    try:
        if os.name=="posix":
            path.chmod(0o600)
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM state WHERE id=1").fetchone()
        state=json.loads(row[0]) if row else {}
        yield state
        if not state:
            db.execute("DELETE FROM state")
        else:
            db.execute("INSERT OR REPLACE INTO state VALUES(1,?)",(json.dumps(state,ensure_ascii=False),))
        db.commit()
    finally:
        db.close()

def clean(state, day):
    d=str(day)
    if state.get("daily",{}).get("date")!=d:
        state.pop("daily",None)
    if state.get("forecast",{}).get("day")!=d:
        state.pop("forecast",None)
    for k in ("trips","skips","issued","topics"):
        if k in state:
            cutoff=day-timedelta(days=1 if k=="issued" else 2 if k=="topics" else 0)
            state[k]={v:w for v,w in state[k].items() if v>=str(cutoff)}
    if "issued" in state:
        state["issued"]=dict(sorted(state["issued"].items())[-2:])

def plan(opts,tz):
    check(opts.keys()=={"at","frequency"} and isinstance(opts["at"],str) and
          re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",opts["at"]) and
          opts["frequency"] in ("daily","weekdays"),"请确认 24 小时制 HH:MM 和 daily 或 weekdays。")
    return dict(opts,tz=tz)

def due(day, settings, state):
    if (settings["frequency"]=="weekdays" and day.weekday()>4) or str(day) in state.get("skips",{}):
        return None
    zone=east.get_zone(settings["tz"])
    wall=datetime.fromisoformat(f"{day}T{settings['at']}")
    # 春季不存在的分钟直接跳过。秋季重复小时只按第一次计。
    when=wall.replace(tzinfo=zone,fold=0)
    if datetime.fromtimestamp(when.timestamp(),zone).replace(tzinfo=None)!=wall:
        return None
    return when

def next_due(now, settings,state):
    local=now.astimezone(east.get_zone(settings["tz"]))
    for n in range(370):
        day=local.date()+timedelta(days=n)
        when=due(day,settings,state)
        if when and when.timestamp()>now.timestamp() and str(day) not in state.get("issued",{}):
            return when.isoformat(timespec="minutes")
    raise ValueError("近期没有可发送日期，请核对设置。")

def gate(local,state,token):
    job=state.get("job")
    if not job or job["binding"]!=token:
        return "未绑定此任务"
    day=local.date()
    when=due(day,job,state)
    if not when:
        return "今日跳过"
    if str(day) in state.get("issued",{}):
        return "今天已经生成过主动晨报"
    if not 0<=local.timestamp()-when.timestamp()<3600:
        return "不在当天发送时段"
    return ""
