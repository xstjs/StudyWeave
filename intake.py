from pathlib import Path
from datetime import datetime
import json, argparse
from study import safe, write, generated, link, digest

BOX='00 资料投递'
BINS=['01 论文','02 课程与教材','03 工程与项目','04 网页与对话','05 随手放']

def setup(root):
    for name in ('Inbox/archive', 'Paper', 'Class', 'Notes', 'Wiki/Theme',
                 'Wiki/Items', 'Ideas', 'Outputs'):
        safe(root, name).mkdir(parents=True, exist_ok=True)
    templates = {
        'Paper/INDEX.md': """# 按问题查文献

[[论文资料索引|全部原件与版本]] · [[Paper/阅读记录|续读]]

从研究问题出发，核实版本后补入。扫描不会覆盖本页，未知留空。

|研究问题|方向|题名与原件|年份与版本|建议读哪里|阅读状态|关联笔记|
|---|---|---|---|---|---|---|
""",
        'Paper/阅读记录.md': """# 论文续读

![[论文停点]]

打开对应记录，按原文位置、未解问题和下一步继续。这里可以补充个人感想。
""",
        '资料分流.md': """# 三个独立入口

- **Paper/**　长期放论文、预印本与技术报告。[[Paper/INDEX|按问题找论文]] · [[Paper/阅读记录|接着读]]
- **Class/课程名/**　教材、讲义和作业放在一起。[[课程资料索引]] · [[课程停点]]
- **Inbox/**　网页、文章、论文解读、对话和工程素材。[[处理清单]] · 整理后获准才移入 archive。

原件可以直接问。需要沉淀时，先比较现有笔记，再决定改哪些文件。[[知识库工作流]]

Notes 按主题存依据和解释，Wiki/Theme 组织学习路线，Wiki/Items 连接跨主题概念。Ideas 存想法，Outputs 放待整理旧产物。
"""}
    for name, content in templates.items():
        target = safe(root, name)
        if not target.exists():
            write(target, content)
    for name, entry in [('学习入口.md', '[[资料分流]] · [[Paper/INDEX|文献检索]] · [[处理清单]]'),
                        ('AGENTS.md', '先读 StudyWeave/guides/知识库工作流.md。三个入口独立处理，本节优先于旧投递说明。')]:
        target = safe(root, name)
        text = target.read_text(encoding='utf8')
        if entry not in text:
            first, _, rest = text.partition('\n')
            write(target, first + '\n\n' + entry + '\n\n' + rest)


def inspect(root, args=None):
    box=safe(root,'Inbox')
    tool=safe(root,'StudyWeave')
    db=safe(root,tool/'intake.json')
    state=json.loads(db.read_text()) if db.exists() else {'seen':{},'events':[]}
    history=state['events']
    old=state['seen']
    page=safe(root,(root/BOX if (root/BOX/'处理清单.md').exists() else box)/'处理清单.md')
    files={}
    issues=[]
    for folder in [box] + [root/BOX/n for n in BINS[2:] if (root/BOX/n).is_dir()]:
        name=str(folder.relative_to(root))
        if not folder.is_dir() or folder.is_symlink():
            issues.append(name+' 目录不可用')
            continue
        for p in sorted(folder.rglob('*')):
            if p == page or p.is_relative_to(box/'archive'):continue
            rel=str(p.relative_to(root))
            if p.is_symlink() or p.name.endswith('.icloud'):
                issues.append(rel+' 待核对链接或下载状态')
                continue
            if any(part.startswith('.') for part in p.relative_to(folder).parts) or p.is_dir():continue
            try:
                if not p.is_file() or not p.stat().st_size: raise ValueError()
                files[rel]=digest(p)
            except (OSError,ValueError):
                issues.append(rel+' 空文件或暂不可读')
    if args:
        key=str(safe(root,args.file).relative_to(root))
        if key not in files or files[key]!=args.sha:raise ValueError('原件有变化，重新扫描并核对版本')
        note=safe(root,args.note) if args.note else None
        if note and (note.suffix!='.md' or not note.is_file() or note.is_relative_to(box)):raise ValueError('请指定投递区外已有的笔记')
        if args.status in ['已融合','已新建','已读部分'] and not (note and args.loc.strip()):raise ValueError('缺少笔记或原文位置')
        if not args.reason.strip():raise ValueError('需说明增量或原因')
        history.append(dict(path=key,sha=args.sha,status=args.status,note=str(note.relative_to(root)) if note else '',loc=args.loc,reason=args.reason,time=datetime.now().isoformat(timespec='seconds')))
    latest={(e['path'],e['sha']):e for e in history}
    refs={}
    inv=tool/'inventory.json'
    if inv.exists():
        for name,h in json.loads(inv.read_text()).items():
            path=name.split('/',1)[1]
            if not path.startswith(BOX+'/') and (root/path).is_file():refs[h]=root/path
    pending=[];done=[];records=[]
    for key,h in files.items():
        e=latest.get((key,h))
        p=root/key
        same=refs.setdefault(h,p)
        label=e['status'] if e else ('版本变化' if key in old and old[key]!=h else '待阅读')
        if not e and old.get(key)!=h:state.setdefault('new',{})[key]=label
        if not e:label=state.get('new',{}).get(key,label)
        line='- **'+label+'** · '+link(page,p,key)+' · `'+h[:12]+'`'
        if same!=p:line+=' · 同内容 '+link(page,same)
        if e and e['note']:
            target=root/e['note']
            if target.is_file():line+=' → '+link(page,target)
            else:issues.append(key+' 落点失效');e=None
        (done if e and label in ('已融合','已新建','重复','无增量') else pending).append(line)
    for key in old.keys()-files.keys():
        if key.startswith(tuple(BOX+'/'+n+'/' for n in BINS[:2])):continue
        if not (root/key).exists():
            src=Path(key)
            archived=box/'archive'/src.relative_to('Inbox') if src.parts[0]=='Inbox' else None
            if archived and archived.is_file() and digest(archived)==old[key] and (key,old[key]) in latest:
                done.append('- 已归档 · '+link(page,archived))
            else:issues.append(key+' 上次存在，本次未找到')
    for e in reversed(history):
        records.append('- '+e['time']+' · '+e['status']+' · '+e['path']+' `'+e['sha'][:12]+'` · '+e['loc']+' · '+e['reason']+(' → '+link(page,root/e['note']) if e['note'] and (root/e['note']).is_file() else ''))
    old.update(files)
    s='# 资料处理清单\n\n[[资料分流]] · [[学习入口]] · 自动生成，请把自己的说明放在资料旁。\n'
    for name,rows in [('待处理',pending),('需核对',issues),('已处理',done),('处理依据与历史',records)]:
        s+='\n## '+name+'（'+str(len(rows))+'）\n\n'+('\n'.join(rows) or '暂无')+'\n'
    generated(page,s)
    write(db,json.dumps(state,ensure_ascii=False,indent=2))
    print('投递',len(files),'待处理',len(pending),'需核对',len(issues),'已处理',len(done))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file',nargs='?')
    parser.add_argument('--sha')
    parser.add_argument('--status',choices=['已融合','已新建','已读部分','延后','重复','无增量'])
    parser.add_argument('--note')
    parser.add_argument('--loc',default='')
    parser.add_argument('--reason',default='')
    a=parser.parse_args()
    if a.file and not a.status:parser.error('需提供处理状态')
    inspect(Path.cwd(),a if a.file else None)
