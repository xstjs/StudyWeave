"""Local Obsidian course and paper companion. Python 3.10+."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
COURSE = Path("05 课程学习")
PAPER = Path("04 文献管理/03 论文研读")
HUB = "学习入口.md"
TYPES = {".pdf", ".md", ".txt", ".docx", ".pptx"}
MARK = "<!-- StudyWeave v1 -->"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def seed(path, text):
    if not path.exists():
        write(path, text)


def safe(root, rel):
    p = (root / rel).resolve()
    if not p.is_relative_to(root):
        raise ValueError("路径超出知识库")
    return p


def link(page, path, label=None):
    target = quote(Path(os.path.relpath(path, page.parent)).as_posix(), safe="/.")
    label = (label or path.name).replace("[", "〔").replace("]", "〕")
    return f"[{label}]({target})"


def install(root):
    dst = safe(root, "StudyWeave")
    for folder, label in [(COURSE, "课程"),(PAPER, "论文")]:
        for suffix in ["资料索引.md","停点.md"]:
            x = safe(root, folder / (label + suffix))
            if x.exists() and not x.read_text(encoding="utf8").startswith(MARK):
                raise ValueError(f"保留已有文件 {x}")
    files = [HERE / "study.py", HERE / "intake.py", *sorted((HERE / "guides").glob("*.md"))]
    if len(files) < 7:
        raise ValueError("缺少 guides 规则")
    for f in files:
        target = safe(root, dst / f.relative_to(HERE))
        if target.exists() and target.read_bytes() != f.read_bytes():
            if digest(target) in ('31c091db59fe375726a604e6c508a5df9e434cb90a5285d5550cd6a3303b58b1', '21751289ff65bba02dad3da8a68baf8e654ff22f25d57c9fa6043e27a591454c', '769180ca902527f119bddbc032864edcecd4de4a8b9216a0d73bcb9fcb701b77', 'daff01cfccf8c5db59c9a15de5a140c675ed8a94e67b802fb5ea38f9c4069dc5', '5c34fee5d548adf438242fb511bae5aeb9d6fd5805cc5de2078b975ea44364ad', '7e94cabe7fd1401bf217b58345b2999b7cb1429ce6efb67c9c99d1923d4b928f') or digest(target) == "ec98b55f148f685f09a7c75315c191937f4209c51ea60c50abb13be6bc4c2d35":
                continue  # Unmodified first release
            raise ValueError(f"检测到不同版本，请先合并 {target}")
    for f in files:
        target = safe(root, dst / f.relative_to(HERE))
        if target.exists() and target.read_bytes() != f.read_bytes():
            seed(safe(root, dst / "backup" / (f.name + "." + digest(target)[:12] + ".txt")), target.read_text(encoding="utf8"))
            write(target, f.read_text(encoding="utf8"))
        else:
            seed(target, f.read_text(encoding="utf8"))
    for folder in (COURSE, PAPER):
        for sub in ("原件", "专题", "记录"):
            safe(root, folder / sub).mkdir(parents=True, exist_ok=True)
    seed(safe(root, dst / "sources.json"), json.dumps({"course": [str(COURSE / "原件")],
         "paper": [str(PAPER / "原件")]}, ensure_ascii=False, indent=2))
    rules = safe(root, "AGENTS.md")
    text = rules.read_text(encoding="utf8") if rules.exists() else "# 学习库\n"
    if MARK not in text:
        if rules.exists():
            seed(safe(root, dst / "backup/AGENTS.original.txt"), text)
        write(rules, text.rstrip() + "\n\n" + MARK + """
## 课程与论文

只在相关学习请求中启用。读 StudyWeave/guides/COMMON.md，再按意图读同目录 LEARNING.md 或 PAPER.md。课程学习、开始上课、讲义、续课走 LEARNING。速读、精读、专项研读、文献调研、续读走 PAPER。多意图可组合。普通问答不强制建笔记。以上文件在本库内，执行命令时以本库为工作目录。保留已有主题和用户明确要求。
""")
    seed(root / HUB, """# 学习入口

## 课程

把同一门课的讲义放进 `Class/课程名/`。在 Codex 中打开本库，说“带我学这门课，按先修关系排课，今天从第一节开始，每次只考一道题”。

[[课程资料索引]] · [[课程停点]]

## 论文

把论文放进 `Paper/`，或在 StudyWeave/sources.json 中加入已有目录。在 Codex 中说“速读这篇论文，告诉我最值得读的图表”。也可以指定精读、专项研读或跨论文调研。

[[论文资料索引]] · [[论文停点]]

## 继续

说“继续上一讲”或“继续上次那篇”。一次只推进一个问题。作答后，要求记录原答、纠错和下一步。自动索引可重建，请把个人笔记放在专题目录。

[[LEARNING]] · [[PAPER]]
""")
    import intake
    intake.setup(root)
    scan(root)


def pages(p):
    ext = p.suffix.lower()
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            raise ValueError("需要 Poppler 的 pdftotext")
        data = subprocess.run(["pdftotext", "-layout", str(p), "-"],
                              capture_output=True, check=True, timeout=120).stdout.decode("utf8")
        parts = data.split("\f")
        return parts[:-1] if parts and not parts[-1].strip() else parts
    if ext in {".docx", ".pptx"}:
        with zipfile.ZipFile(p) as z:
            names = ["word/document.xml"] if ext == ".docx" else sorted(
                (n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                key=lambda s: int(re.search(r"\d+", s)[0]))
            result = []
            for n in names:
                tree = ET.fromstring(z.read(n))
                result.append("\n".join("".join(t.text or "" for t in node.iter()
                              if t.tag.endswith("}t")) for node in tree.iter() if node.tag.endswith("}p")))
            return result
    if ext not in TYPES:
        raise ValueError("不支持此文件类型")
    return [p.read_text(encoding="utf-8-sig")]


def excerpt(path, start, end):
    parts = pages(path)
    if not 1 <= start <= end <= len(parts):
        raise ValueError(f"有效范围 1–{len(parts)}")
    for i in range(start, end+1):
        print(f"--- {path.name} [{i}/{len(parts)}] ---")
        print(parts[i-1].strip() or "本页无可提取文本，需查看原图或 OCR")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def generated(p, text):
    if p.exists() and not p.read_text(encoding="utf8").startswith(MARK):
        raise ValueError(f"保留已有用户文件 {p}")
    write(p, MARK + "\n" + text)


def scan(root):
    tool = safe(root, "StudyWeave")
    cfg = json.loads(safe(root,tool / "sources.json").read_text(encoding="utf8"))
    db = safe(root, tool / "inventory.json")
    before = json.loads(db.read_text(encoding="utf8")) if db.exists() else {}
    after = {}
    for mode, folder, label in [("course", COURSE, "课程"), ("paper", PAPER, "论文")]:
        base = safe(root, folder)
        index = base / (label + "资料索引.md")
        seen = {}
        paths = set()
        issues = []
        from intake import BOX, BINS
        extra = Path(BOX) / BINS[0 if mode == "paper" else 1]
        sources = list(cfg[mode])
        primary = "Paper" if mode=="paper" else "Class"
        if (root/primary).is_dir():sources.append(primary)
        if (root / extra).is_dir():
            sources.append(str(extra))
        for rel in dict.fromkeys(sources):
            src = safe(root, rel)
            if not src.is_dir():
                issues.append(f"目录不可用：{rel}")
                continue
            for p in src.rglob("*"):
                if p in (root/"Paper/INDEX.md",root/"Paper/阅读记录.md"):continue
                if p.is_file() and p.suffix.lower() in TYPES and not p.name.startswith("."):
                    paths.add(safe(root, p))
        lines = []
        group = None
        for p in sorted(paths):
            key = mode + "/" + str(p.relative_to(root))
            try:
                sha = digest(p)
                if not p.stat().st_size:
                    raise ValueError("空文件或未下载")
            except (OSError, ValueError) as e:
                issues.append(f"{p.name} 需核对：{e}")
                if key in before:
                    after[key] = before[key]
                continue
            after[key] = sha
            if p.parent != group:
                group = p.parent
                lines.append("\n## " + str(group.relative_to(root)) + "\n")
            extra = ""
            if sha in seen:
                extra = " · 同内容 " + link(index, seen[sha])
            seen.setdefault(sha, p)
            lines.append("- " + link(index, p) + " · `" + sha[:10] + "`" + extra)
        missing = [k for k in before if k.startswith(mode + "/") and k not in after]
        for k in missing:
            issues.append("上次收录，当前未找到：" + k.split("/",1)[1])
            after[k] = before[k]
        count = len(paths)
        generated(index, f"# {label}资料索引\n\n[[学习入口]] · [[{label}停点]]\n\n"
                  f"发现 {count} 份材料，按内容去重后 {len(seen)} 份可读取。索引不代表已学。\n"
                  + "\n".join(lines) + "\n\n## 待核对\n\n" + ("\n".join("- "+i for i in issues) or "无") + "\n")
        print(label, count, "份，待核对", len(issues))
        refresh(base, label)
    changes = [k for k,h in after.items() if before.get(k)!=h]
    if changes:
        history = safe(root, tool/"资料变更.md")
        with history.open("a", encoding="utf8") as f:
            f.write("\n## "+datetime.now().isoformat(timespec="seconds")+"\n\n")
            for k in changes:
                f.write("- "+("版本变化 " if k in before else "新增 ")+k+" · "+after[k][:10]+"\n")
    write(db, json.dumps(after, ensure_ascii=False, indent=2))


    if (root / "Inbox").is_dir():
        from intake import inspect
        inspect(root)


def refresh(base, label):
    page = base / (label+"停点.md")
    entries = []
    for p in sorted((base/"记录").glob("*/*.md"), reverse=True, key=lambda x:x.name):
        safe(base, p)
        text = p.read_text(encoding="utf8")
        line = next((a for a in text.splitlines() if a.startswith("下一步　")), "")
        entries.append("- "+link(page,p,p.parent.name+" · "+p.stem)+"　"+line)
    generated(page, "# "+label+"停点\n\n[[学习入口]] · 最新在前，原始记录在「记录」目录。\n\n"
              + ("\n".join(entries) or "尚无真实学习记录。开始后再保存。")+"\n")


def record(root, a):
    if not re.fullmatch(r"[\w .一-鿿（）()-]+",a.topic) or a.topic.strip(". ")=="":
        raise ValueError("请使用简短主题名，不含路径分隔符")
    folder, label = (COURSE,"课程") if a.kind=="course" else (PAPER,"论文")
    base = safe(root,folder)
    p = safe(root,base/"记录"/a.topic/(datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".md"))
    if bool(a.answer)!=bool(a.feedback):
        raise ValueError("原答与反馈需要一起提供")
    if not all(x.strip() for x in (a.source,a.point,a.question,a.next)):
        raise ValueError("来源、停点、问题和下一步不可为空")
    text = f"# {a.topic}\n\n[[{label}停点]]\n\n来源　{a.source}\n\n停在　{a.point}\n\n问题　{a.question}\n\n"
    if a.answer:
        text += "## 实际回答\n\n"+a.answer+"\n\n## 反馈与待验证点\n\n"+a.feedback+"\n\n"
    else:
        text += "尚未作答。\n\n"
    write(p, text+"下一步　"+a.next+"\n")
    refresh(base,label)
    print(p.relative_to(root))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--vault", type=Path, required=True)
    sub=parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("install")
    sub.add_parser("scan")
    r=sub.add_parser("read")
    r.add_argument("path")
    r.add_argument("start",type=int)
    r.add_argument("end",type=int,nargs="?")
    r=sub.add_parser("record")
    r.add_argument("kind",choices=["course","paper"])
    r.add_argument("topic")
    for k in ("source","point","question","next","answer","feedback"):
        r.add_argument("--"+k,required=k not in ("answer","feedback"))
    a=parser.parse_args()
    root=a.vault.expanduser().resolve(strict=True)
    if a.cmd=="install":
        install(root)
    elif a.cmd=="scan":
        scan(root)
    elif a.cmd=="read":
        excerpt(safe(root,a.path),a.start,a.end or a.start)
    else:
        record(root,a)


if __name__=="__main__":
    main()
