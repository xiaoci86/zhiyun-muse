"""独立进程定时联调。只在临时目录里投递，不会在系统或 Muse 留下任务。"""
import concurrent.futures
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sched
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

TZ=timezone(timedelta(hours=8))

def stamp():
    return datetime.now(TZ).isoformat(timespec="seconds")

def trial(root):
    with tempfile.TemporaryDirectory(prefix="zy-clock-") as folder:
        env=dict(os.environ,ZHIYUN_HOME=str(Path(folder)/"home"))
        command=[sys.executable,"-B",str(root/"scripts"/"zhiyun.py")]
        def run(cmd,data=None,flags=()):
            argv=command+[cmd]+list(flags)+(["--json"] if data is not None else [])
            proc=subprocess.run(argv,cwd=folder,input=json.dumps(data),env=env,encoding="utf-8",
                                capture_output=True,timeout=35)
            if proc.returncode:
                raise RuntimeError(proc.stdout+proc.stderr)
            return json.loads(proc.stdout)
        birth=dict(date="1990-05-15",place="杭州",calendar="solar",tz="Asia/Shanghai",time="14:30")
        run("save",dict(tz="Asia/Shanghai",birth=birth,items=["橙色围巾"]),["--confirm"])
        due=(datetime.now(TZ)+timedelta(seconds=78)).replace(second=0,microsecond=0)
        config={"at":due.strftime("%H:%M"),"frequency":"daily"}
        plan=run("plan",config)
        token=plan["binding"]
        assert plan["next"]==due.isoformat(timespec="minutes")
        run("bind",dict(config,binding=token),["--confirm"])
        inbox=Path(folder)/"inbox"
        task=["dispatch","--binding",token]
        assert all(v not in " ".join(task) for v in ("橙色围巾","1990-05-15","杭州"))
        queue=sched.scheduler(time.time,time.sleep)
        log={"scope":"本机时钟触发、独立进程、临时收件箱。未连接 Muse。","configured":stamp(),"due":due.isoformat(),"frequency":"daily","task":"dispatch --binding <id>"}
        print(json.dumps(log,ensure_ascii=False),flush=True)
        def delivery(_):
            return run(task[0],flags=task[1:])
        def tick():
            log["triggered"]=stamp()
            # 两个进程同时收到同一日任务，只有一个获准返回可投递文本。
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                output=list(pool.map(delivery,(0,1)))
            messages=[m for m in output if m.get("send")]
            assert len(messages)==1, output
            text=messages[0]["text"]
            attachment=Path(messages[0]["attachment"])
            assert attachment.is_file() and attachment.parent==Path(env["ZHIYUN_HOME"])
            svg=attachment.read_text("utf8")
            words="".join(ET.fromstring(svg).itertext())
            for k in ("财运","事业运","感情运","宜","忌","注意","幸运色","穿搭","庚金日主"):
                assert k in words and k in text
            assert all(k not in words for k in ("杭州","橙色围巾","1990","14:30"))
            assert "橙色围巾" in messages[0]["caption"]
            manual=subprocess.run(command+["today","--svg"],cwd=folder,env=env,capture_output=True,
                                  encoding="utf8",timeout=35,check=True)
            assert manual.stdout.strip()==svg
            log.update(attachment="SVG",bytes=attachment.stat().st_size,consistent=True)
            with inbox.open("x",encoding="utf-8") as fp:
                fp.write(text)
            assert all(k in inbox.read_text(encoding="utf-8") for k in
                       ("橙色围巾","庚金日主","注意","穿搭","今日运势")), text
            assert not any(k in text for k in ("塔罗","正位","逆位","个人日","出生","杭州","1990")),text
            log.update(received=stamp(),messages=1,duplicates_suppressed=1,text=text)
            assert run("today")["text"]==text
            assert not delivery(None)["send"]
            next_when=datetime.fromisoformat(run("show")["next"])
            assert next_when==due+timedelta(days=1)
            event=queue.enterabs(next_when.timestamp(),0,tick)
            log["next_before_cancel"]=next_when.isoformat()
            queue.cancel(event)
            run("pause",flags=["--confirm"])
            assert not run("show")["local_binding"] and not delivery(None)["send"]
            assert not attachment.exists()
            run("clear",flags=["--confirm"])
            assert not run("show")["saved"]
            log["remaining"]=len(queue.queue)
        queue.enterabs(due.timestamp(),0,tick)
        queue.run()
        return log

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    base=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
    result=trial(base)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
