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

    def test_inbox(self):
        import intake
        box = self.r / 'Inbox'
        for name in ['Inbox/archive','Paper','Class','Notes','Wiki/Theme','Wiki/Items','Ideas','Outputs']:
            self.assertTrue((self.r / name).is_dir())
        p = box / '示例.md'
        (self.r/'Paper/示例.md').write_text('第一版')
        p.write_text('第一版')
        (box / '副本.md').write_text('第一版')
        s.scan(self.r)
        page = box / '处理清单.md'
        self.assertIn('同内容', page.read_text())
        self.assertIn('示例.md', (self.r / s.PAPER / '论文资料索引.md').read_text())
        note = self.r / '主题.md'
        note.write_text('原理')
        a = argparse.Namespace(file=str(p), sha=s.digest(p), status='已读部分',
                               note=str(note), loc='第二页', reason='还需核对图表')
        intake.inspect(self.r, a)
        self.assertIn('待处理（2）', page.read_text())
        a.status = '已融合'
        intake.inspect(self.r, a)
        self.assertIn('已处理（1）', page.read_text())
        note.unlink()
        s.scan(self.r)
        self.assertIn('落点失效', page.read_text())
        p.write_text('第二版')
        with self.assertRaises(ValueError):
            intake.inspect(self.r, a)
        s.scan(self.r)
        self.assertIn('版本变化', page.read_text())

    def test_inbox_preserves_notes(self):
        p = self.r / 'Inbox/处理清单.md'
        p.write_text('私人笔记')
        with self.assertRaises(ValueError):
            s.scan(self.r)
        self.assertEqual(p.read_text(), '私人笔记')

    def test_three_sources(self):
        r = self.r
        (r/'Paper/INDEX.md').write_text('手工问题')
        (r/'Class/教材.md').write_text('第一章')
        (r/'Paper/文献.md').write_text('摘要')
        (r/'Inbox/archive/剪藏.md').write_text('旧资料')
        s.scan(r)
        paper = (r/s.PAPER/'论文资料索引.md').read_text()
        self.assertIn('文献.md', paper)
        self.assertNotIn('INDEX.md', paper)
        self.assertNotIn('阅读记录.md', paper)
        self.assertIn('教材.md', (r/s.COURSE/'课程资料索引.md').read_text())
        self.assertIn('待处理（0）', (r/'Inbox/处理清单.md').read_text())
        self.assertEqual((r/'Paper/INDEX.md').read_text(), '手工问题')
