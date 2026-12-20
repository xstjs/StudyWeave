from pathlib import Path
from datetime import datetime
import json, argparse
from study import safe, write, generated, link, digest

BOX='00 资料投递'
BINS=['01 论文','02 课程与教材','03 工程与项目','04 网页与对话','05 随手放']

def setup(root):
    box = safe(root, BOX)
    for name in BINS:
        safe(root, box / name).mkdir(parents=True, exist_ok=True)
    instructions = safe(root, box / '投递说明.md')
    if not instructions.exists():
        write(instructions, """# 资料投递

把文件或文件夹拖到下面任一目录，然后在 Codex 说“吸收新增资料，告诉我哪些结论改变了”。

- 01 论文 / 02 课程与教材　同时进入对应的资料索引。
- 03 工程与项目　放设计、脱敏日志或复盘。
- 04 网页与对话　放网页摘录、带链接的笔记或对话导出。
- 05 随手放　还没想好分类的材料放这里。

查看 [[处理清单]]，已读部分可以继续。扫描只更新清单，不自动阅读或修改原件。请把个人说明写在单独的笔记里。

[[资料吸收规则]] · [[学习入口]]
""")
    home = safe(root, '学习入口.md')
    if '[[投递说明]]' not in home.read_text(encoding='utf8'):
        write(home, home.read_text(encoding='utf8').rstrip() + '\n\n## 新资料\n\n[[投递说明]] · [[处理清单]] · [[资料吸收规则]]\n')
    rules = safe(root, 'AGENTS.md')
    text = rules.read_text(encoding='utf8')
    if 'guides/资料吸收规则.md' not in text:
        write(rules, text.rstrip() + '\n\n用户要求吸收材料、处理投递箱或继续整理时，先读 StudyWeave/guides/资料吸收规则.md，在库根运行 `python3 StudyWeave/study.py --vault . scan`，按范围核对原件并登记处理依据。\n')


def inspect(root, args=None):
    box=safe(root,BOX)
    tool=safe(root,'StudyWeave')
    db=safe(root,tool/'intake.json')
    state=json.loads(db.read_text()) if db.exists() else {'seen':{},'events':[]}
    history=state['events']
    old=state['seen']
    page=safe(root,box/'处理清单.md')
    files={}
    issues=[]
    for name in BINS:
        folder=box/name
        if not folder.is_dir() or folder.is_symlink():
            issues.append(name+' 目录不可用')
            continue
        for p in sorted(folder.rglob('*')):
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
        line='- **'+label+'** · '+link(page,p,str(p.relative_to(box)))+' · `'+h[:12]+'`'
        if same!=p:line+=' · 同内容 '+link(page,same)
        if e and e['note']:
            target=root/e['note']
            if target.is_file():line+=' → '+link(page,target)
            else:issues.append(key+' 落点失效');e=None
        (done if e and label in ('已融合','已新建','重复','无增量') else pending).append(line)
    for key in old.keys()-files.keys():
        if not (root/key).exists():issues.append(key+' 上次存在，本次未找到')
    for e in reversed(history):
        records.append('- '+e['time']+' · '+e['status']+' · '+e['path']+' `'+e['sha'][:12]+'` · '+e['loc']+' · '+e['reason']+(' → '+link(page,root/e['note']) if e['note'] and (root/e['note']).is_file() else ''))
    old.update(files)
    s='# 资料处理清单\n\n[[投递说明]] · [[学习入口]] · 自动生成，请把自己的说明放在资料旁。\n'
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
