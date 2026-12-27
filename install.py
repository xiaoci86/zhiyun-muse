"""从已核对的知运发布目录安装。无网络，不创建定时任务，不迁移个人档案。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parent
BASE = {"SKILL.md", "README.md", "LICENSE", "VERSION", "install.py"}
SCRIPTS = {"east.py", "west.py", "routine.py", "life.py", "poster.py",
           "report.py", "oracle.py", "palette.py", "scenery.py", "dayprint.py", "zhiyun.py", "tarot.json", "guide.py", "panel.py",
           "orient.py", "astro.py", "pocket.py", "reading.py", "romance.py", "cycles.py", "natal.py"}
VENDOR = {"LICENSE", "NOTICE.md", "tzdata-LICENSE", "tzdata-LICENSE_APACHE", "zones.json", "cities.json"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plain(path):
    """不跟随链接，Windows 目录联接也视作链接。"""
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and not (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ), f"拒绝链接或重解析点：{path}")
    if stat.S_ISDIR(info.st_mode):
        return True
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"需要独立普通文件：{path}")
    return False


def allowed(name):
    parts = name.split("/")
    if len(parts) == 1:
        return name in BASE
    if any(part.startswith(".") for part in parts):
        return False
    if parts[0] == "references":
        return name.endswith(".md") and not re.search(
            r"(?i)(password|private[_-]?key|secret|credential|api[_-]?key|token|密钥|密码)", name)
    if len(parts) == 2 and parts[0] == "scripts":
        return parts[1] in SCRIPTS
    if parts[:2] == ["scripts", "vendor"]:
        return ((len(parts) == 3 and parts[2] in VENDOR) or
                (parts[2] == "lunar_python" and name.endswith(".py")
                 and all(Path(p).stem.isidentifier() for p in parts[3:])))
    return False


def contents(root, source=False):
    require(plain(root), f"需要目录：{root}")
    data = {}

    def visit(folder):
        for entry in folder.iterdir():
            name = entry.relative_to(root).as_posix()
            if source and folder == root and name not in BASE | {"scripts", "references"}:
                continue
            if plain(entry):
                if entry.name == "__pycache__":
                    if not source:
                        for item in entry.iterdir():
                            require(not plain(item) and item.suffix == ".pyc", "缓存中有其他文件。")
                    continue
                before = len(data)
                visit(entry)
                require(source or len(data) > before, f"有额外目录，原样保留：{name}")
            elif allowed(name):
                blob = entry.read_bytes()
                if source:
                    require(not re.search(
                        rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?m:^\s*(?:api[_-]?key|password|secret|token)\s*[:=]\s*[\"']?\S{12,})",
                        blob, re.I), f"文件疑似包含凭据，请先检查：{name}")
                data[name] = blob
            elif not source:
                raise ValueError(f"有未托管文件，原样保留：{name}")

    visit(root)
    if source:
        required = BASE | {"scripts/" + n for n in SCRIPTS}
        required |= {"scripts/vendor/" + n for n in VENDOR | {"lunar_python/__init__.py"}}
        missing = required - data.keys()
        require(not missing, "发布包缺少 " + "、".join(sorted(missing)))
    require(len({k.casefold() for k in data}) == len(data), "文件名存在大小写冲突。")
    return data


def version(data):
    value = data.get("VERSION", b"").decode("utf-8-sig").strip()
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value), "无法识别知运版本。")
    return value


def receipt(data):
    info = {"skill": "zhiyun", "version": version(data),
            "files": {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}}
    return json.dumps(info, sort_keys=True).encode("utf-8")


def doctor(folder, stage):
    with TemporaryDirectory(prefix="zhiyun-profile-") as profile:
        env = dict(os.environ, ZHIYUN_HOME=profile, PYTHONUTF8="1")
        for key in ("PYTHONHOME", "PYTHONPATH", "PYTHONSAFEPATH"):
            env.pop(key, None)
        proc = subprocess.run([sys.executable, "-B", "-s", "scripts/zhiyun.py", "doctor"],
                              cwd=folder, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=60)
    require(proc.returncode == 0, stage + "自检失败，请核对发布包和 Python 环境。")
    print(stage + "自检通过。")


def inspect(target, marker):
    current = contents(target) if os.path.lexists(target) else None
    previous = None
    if os.path.lexists(marker):
        require(not plain(marker), "安装清单异常。")
        previous = marker.read_bytes()
        require(current and previous == receipt(current),
                "现有文件与知运安装清单不符，已保留原样。")
    return current, previous


def install(target, confirm=False, upgrade=False):
    require(sys.version_info >= (3, 10), "知运需要 Python 3.10 或更高版本。")
    require(target.is_absolute() and target.name == "zhiyun" and ".." not in target.parts,
            "请提供以 zhiyun 结尾的绝对路径。")
    target = target.parent.resolve() / target.name
    require(ROOT not in target.parents and target not in ROOT.parents, "安装目录不可与源目录嵌套。")
    data = contents(ROOT, source=True)
    marker = target.parent / ".zhiyun-install.json"
    current, previous = inspect(target, marker)
    new = version(data)
    change = bool(current and current != data)
    if change:
        require(previous, "现有目录没有匹配的安装清单，无法认可为可升级的知运版本。")
        old = version(current)
        require(tuple(map(int, new.split("."))) > tuple(map(int, old.split("."))),
                "仅支持升级到更高版本，请检查发布包或本地修改。")
        print(f"升级 {old} → {new}，将备份旧包。")
    print(f"知运 {new} · {len(data)} 个文件 · {sum(map(len, data.values())):,} 字节\n目标 {target}")
    if not confirm:
        if current == data:
            print("仅预览。全包一致，确认后只做自检。")
            return
        print("仅预览。确认后加 --confirm" + (" --upgrade" if change else "") +
              "。仅安装技能和记录文件校验值，不创建提醒或个人档案。")
        return
    if current == data:
        doctor(target, "现有版本")
        print("全包一致，未重复写入。")
        return
    require(not change or upgrade, "升级还需明确指定 --upgrade。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent, prefix=".zhiyun-stage-") as workdir:
        work = Path(workdir)
        staged = work / "payload"
        for rel, value in data.items():
            path = staged / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
        doctor(staged, "安装前")
        require(contents(staged) == data, "预检后文件发生变化，取消安装。")
        record = work / "receipt"
        record.write_bytes(receipt(data))
        if change:
            backup = target.parent / f".zhiyun-backup-{old}-{uuid4().hex[:10]}.zip"
            with ZipFile(backup, "x", compression=ZIP_DEFLATED) as archive:
                for rel, blob in current.items():
                    archive.writestr("zhiyun/" + rel, blob)
                archive.writestr(marker.name, previous)
            print("原版备份", backup)
        require(inspect(target, marker) == (current, previous), "目标目录已变化，取消安装。")
        # 保留旧目录直至安装后自检通过。若目录被占用，旧版仍在工作目录之外。
        saved = target.parent / (".zhiyun-old-" + uuid4().hex)
        if current is not None:
            target.rename(saved)
        moved = False
        try:
            staged.rename(target)
            moved = True
            doctor(target, "安装后")
            require(contents(target) == data, "安装后文件与发布包不一致。")
            require((not os.path.lexists(marker) if previous is None else
                     not plain(marker) and marker.read_bytes() == previous),
                    "安装期间清单已变化，取消安装。")
            record.replace(marker)
        except BaseException:
            if moved:
                try:
                    unchanged = contents(target) == data
                except (OSError, ValueError):
                    unchanged = False
                if unchanged:
                    target.rename(staged)
                else:
                    keep = target.parent / (".zhiyun-interrupted-" + uuid4().hex)
                    target.rename(keep)
                    print("安装过程中有文件变动，单独保留在", keep, file=sys.stderr)
            if current is not None:
                saved.rename(target)
            print("安装未完成，已恢复原状。", file=sys.stderr)
            raise
        if current is not None:
            try:
                if contents(saved) == current:
                    saved.rename(work / "old")
            except (OSError, ValueError):
                pass
            if os.path.lexists(saved):
                print("旧目录另行保留在", saved)
    print("知运已安装。本次没有创建或改动定时任务。")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", type=Path, default=Path.home()/"workspace"/"custom-skills"/"zhiyun")
    parser.add_argument("--confirm", action="store_true", help="确认写入")
    parser.add_argument("--upgrade", action="store_true", help="允许升级并备份已识别的旧版本")
    try:
        install(**vars(parser.parse_args()))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print("知运安装未完成。", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
