import unittest
import tempfile
import zipfile
from pathlib import Path
import argparse
import study as s

class Study(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r=Path(tmp.name).resolve()
        (self.r/"AGENTS.md").write_text("我的约定\n")
        s.install(self.r)

    def test_install_twice(self):
        s.install(self.r)
        self.assertEqual((self.r/"AGENTS.md").read_text().count(s.MARK),1)
        self.assertEqual((self.r/"StudyWeave/backup/AGENTS.original.txt").read_text(),"我的约定\n")

    def test_scan(self):
        p=self.r/s.COURSE/"原件/课 A.md"
        q=p.with_name("课 B.md")
        p.write_text("一")
        q.write_text("一")
        s.scan(self.r)
        index=self.r/s.COURSE/"课程资料索引.md"
        self.assertIn("同内容",index.read_text())
        p.write_text("二")
        q.unlink()
        s.scan(self.r)
        self.assertIn("未找到",index.read_text())
        self.assertIn("版本变化",(self.r/"StudyWeave/资料变更.md").read_text())

    def test_stops(self):
        a=argparse.Namespace(topic="力学",kind="course",point="第一讲",source="讲义",question="为什么",next="继续",answer=None,feedback=None)
        s.record(self.r,a)
        a.answer="试答"
        with self.assertRaises(ValueError):
            s.record(self.r,a)
        a.feedback="再看单位"
        s.record(self.r,a)
        self.assertEqual(len(list((self.r/s.COURSE/"记录").rglob("*.md"))),2)
        self.assertNotIn("力学",(self.r/s.PAPER/"论文停点.md").read_text())

    def test_guards(self):
        with self.assertRaises(ValueError):
            s.safe(self.r,"../a")
        target=self.r/s.PAPER/"论文资料索引.md"
        target.write_text("个人笔记")
        with self.assertRaises(ValueError):
            s.scan(self.r)
        self.assertEqual(target.read_text(),"个人笔记")

    def test_slides(self):
        p=self.r/"test.pptx"
        with zipfile.ZipFile(p,"w") as z:
            for i in (10,2):
                z.writestr(f"ppt/slides/slide{i}.xml",f'<a:p xmlns:a="urn:x"><a:t>{i}</a:t></a:p>')
        self.assertEqual(s.pages(p),["2","10"])
