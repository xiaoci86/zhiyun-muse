"""只在临时文件夹运行安装器，不读取真实档案。"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


DOCTOR = """
from pathlib import Path
import os, sys
assert sys.argv[1:] == ['doctor'] and sys.dont_write_bytecode
profile = Path(os.environ['ZHIYUN_HOME'])
assert profile != Path(os.environ['FAKE_HOME'])
(profile / 'probe').write_text('ok')
phase = 'after' if Path.cwd().name == 'zhiyun' else 'before'
with Path(os.environ['CHECK_LOG']).open('a',encoding='utf8') as log:
    print(phase, profile, sep='|', file=log)
if phase == os.getenv('FAIL_DOCTOR'):
    sys.exit(7)
if phase == 'after' and os.getenv('FAIL_DOCTOR') == 'new-file':
    Path('new.txt').write_bytes(b'keep')
"""


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "解压目录"
        self.target = self.root / "技能" / "zhiyun"
        self.record = self.target.parent / ".zhiyun-install.json"
        self.log = self.root / "checks"
        self.home = self.root / "私有档案"
        self.home.mkdir()
        self.write("SKILL.md", "---\nname: zhiyun\n---\n")
        self.write("VERSION", "0.1.0\n")
        self.write("scripts/zhiyun.py", DOCTOR)
        for sub in ("guide.py", "panel.py", "orient.py", "astro.py", "pocket.py", "reading.py", "romance.py", "cycles.py", "natal.py", "east.py", "west.py", "life.py", "poster.py", "report.py", "oracle.py", "palette.py", "scenery.py", "dayprint.py", "routine.py",
                    "tarot.json", "vendor/lunar_python/test.py", "vendor/lunar_python/__init__.py",
                    "vendor/LICENSE", "vendor/zones.json", "vendor/cities.json", "vendor/NOTICE.md", "vendor/tzdata-LICENSE",
                    "vendor/tzdata-LICENSE_APACHE"):
            self.write("scripts/" + sub)
        for path in ("LICENSE", "README.md", "references/中文/使用.md", "references/skip.txt",
                     "tests/unit.py", "scripts/.env", "scripts/password.txt", "scripts/local.py",
                     "scripts/__pycache__/cache.pyc", "scripts/vendor/key.pem", "notes.md"):
            self.write(path)
        shutil.copyfile(Path(__file__).resolve().parents[1]/"install.py", self.source/"install.py")

    def write(self, relative, text=""):
        path = self.source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def invoke(self, *flags, target=None, error=False, fail=""):
        result = subprocess.run(
            [sys.executable, "-B", str(self.source/"install.py"), "--target", str(target or self.target), *flags],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=20,
            env=dict(os.environ, CHECK_LOG=str(self.log), ZHIYUN_HOME=str(self.home),
                     FAKE_HOME=str(self.home), FAIL_DOCTOR=fail))
        self.assertEqual(result.returncode, 1 if error else 0, result.stdout + result.stderr)
        self.assertFalse(list(self.home.iterdir()))
        return result.stdout + result.stderr

    def test_preview_and_copy_allowlist(self):
        self.assertIn("仅预览", self.invoke())
        self.assertFalse(self.target.parent.exists())
        self.assertFalse(self.log.exists())
        self.invoke("--confirm")
        for path in ("references/中文/使用.md", "scripts/tarot.json", "scripts/vendor/lunar_python/test.py",
                     "scripts/vendor/LICENSE", "scripts/vendor/zones.json", "install.py"):
            self.assertTrue((self.target/path).is_file())
        for path in ("tests", "notes.md", "references/skip.txt", "scripts/__pycache__", "scripts/.env",
                     "scripts/password.txt", "scripts/local.py", "scripts/vendor/key.pem"):
            self.assertFalse((self.target/path).exists())
        calls = [line.split("|") for line in self.log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([k for k, _ in calls], ["before", "after"])
        for _, path in calls:
            self.assertFalse(Path(path).exists())
        version = self.target / "VERSION"
        mtime = version.stat().st_mtime_ns
        self.assertIn("全包一致", self.invoke("--confirm"))
        self.assertEqual(mtime, version.stat().st_mtime_ns)

    def test_upgrade_backup(self):
        self.invoke("--confirm")
        old = self.record.read_bytes()
        self.write("VERSION", "0.2.0")
        self.assertIn("--upgrade", self.invoke("--confirm", error=True))
        self.assertIn("--upgrade", self.invoke())
        self.assertEqual(self.record.read_bytes(), old)
        self.invoke("--confirm", "--upgrade")
        self.assertEqual((self.target/"VERSION").read_text(), "0.2.0")
        backup, = self.target.parent.glob(".zhiyun-backup-*.zip")
        with ZipFile(backup) as f:
            self.assertEqual(f.read("zhiyun/VERSION").strip(), b"0.1.0")
            self.assertEqual(f.read(self.record.name), old)
        self.write("VERSION", "0.1.0")
        self.invoke("--confirm", "--upgrade", error=True)
        self.assertEqual((self.target/"VERSION").read_text(), "0.2.0")

    def test_pre_and_post_install_rollback(self):
        for fail in ("before", "after"):
            self.invoke("--confirm", fail=fail, error=True)
            self.assertFalse(self.target.exists())
            self.assertFalse(self.record.exists())
        self.invoke("--confirm")
        old = self.record.read_bytes()
        self.write("VERSION", "0.1.1")
        self.write("README.md", "新版")
        for fail in ("before", "after"):
            self.invoke("--confirm", "--upgrade", fail=fail, error=True)
            self.assertEqual((self.target/"VERSION").read_text().strip(), "0.1.0")
            self.assertEqual((self.target/"README.md").read_bytes(), b"")
            self.assertEqual(self.record.read_bytes(), old)
            self.assertFalse(list(self.target.parent.glob(".zhiyun-stage-*")))

    def test_keep_unknown_and_modified(self):
        self.target.mkdir(parents=True)
        local = self.target/"SKILL.md"
        local.write_bytes(b"unowned")
        self.invoke("--confirm", "--upgrade", error=True)
        self.assertEqual(local.read_bytes(), b"unowned")
        local.unlink()
        self.invoke("--confirm")
        self.write("VERSION", "0.2.0")
        note = self.target / "日记.txt"
        note.write_bytes(b"personal")
        self.invoke("--confirm", "--upgrade", error=True)
        self.assertEqual(note.read_bytes(), b"personal")
        note.unlink()
        local.write_bytes(b"edited")
        self.invoke("--confirm", "--upgrade", error=True)
        self.assertEqual(local.read_bytes(), b"edited")

    def test_preserve_new_file_during_upgrade(self):
        self.invoke("--confirm")
        self.write("VERSION", "0.1.1")
        self.invoke("--confirm", "--upgrade", error=True, fail="new-file")
        preserved, = self.target.parent.glob(".zhiyun-interrupted-*/new.txt")
        self.assertEqual(preserved.read_bytes(), b"keep")
        self.assertEqual((self.target/"VERSION").read_text().strip(), "0.1.0")

    def test_bad_target_and_malformed_package(self):
        for target in ("zhiyun", self.root/"not-zhiyun", self.source/"out"/"zhiyun"):
            self.invoke("--confirm", target=target, error=True)
        self.write("references/文档.md", "API_KEY='abc123456789test'")
        self.assertIn("凭据", self.invoke("--confirm", error=True))
        self.write("references/文档.md", "")
        (self.source/"scripts/tarot.json").unlink()
        self.assertIn("tarot.json", self.invoke("--confirm", error=True))
        self.assertFalse(self.target.exists())

    def test_refuse_link(self):
        try:
            os.link(self.source/"README.md", self.source/"references"/"link.md")
        except OSError as exc:
            self.skipTest(str(exc))
        self.invoke("--confirm", error=True)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
