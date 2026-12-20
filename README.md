# StudyWeave

**在 Obsidian 里学一门课，读透一篇论文，下次从没答完的那道题继续。**

StudyWeave 把本地资料索引、Codex 教学规则和 Markdown 学习记录放在同一个库。Python 负责扫描、查重、提取文字和维护停点，Codex 负责理解材料、规划、讲解与反馈。现有笔记和原始附件可以留在原位。

[课程规则](guides/LEARNING.md) · [论文规则](guides/PAPER.md) · [练习课](examples/练习课.md) · [论文练习单](examples/论文任务.md)

## 五分钟开始

需要 Python 3.10+，阅读 PDF 另需 Poppler 的 pdftotext。macOS 可用 `brew install poppler`，Debian 或 Ubuntu 可用 `sudo apt install poppler-utils`。交互教学需要可读取本地文件的 Codex。

在仓库之外选一个已有的 Obsidian 库目录。首次使用可以新建空目录试跑。

```sh
git clone https://github.com/xstjs/StudyWeave.git
cd StudyWeave
VAULT="$HOME/StudyWeave-demo"
mkdir -p "$VAULT"
python3 study.py --vault "$VAULT" install
cp -n examples/练习课.md "$VAULT/Class/"
python3 study.py --vault "$VAULT" scan
```

用 Obsidian 和 Codex 分别打开同一目标目录。在 Obsidian 看《学习入口》，在 Codex 新对话中直接说：

> 带我学《练习课》。先告诉我需要哪些基础，从第一节开始讲。讲完给一道迁移题，等我回答，再把错因和下次第一步记下来。

### 把新材料融进已有知识

参照 [KnowledgeHub](https://github.com/YunHDan/KnowledgeHub) 的[分流与汇总方式](guides/知识库工作流.md)，先选入口。

|入口|放什么|接下来做什么|
|---|---|---|
|Paper/|论文、预印本、技术报告|从 Paper/INDEX.md 按问题检索，从 Paper/阅读记录.md 续读|
|Class/课程名/|教材、讲义、作业|分析先修关系，按节点教学|
|Inbox/|网页、对话、论文解读和工程材料|比较增量，验收并获准后才归档到 Inbox/archive/|

Notes 按主题写证据与推导，Wiki/Theme 综合学习顺序和未解问题，Wiki/Items 解释跨主题概念。Ideas 和 Outputs 保留想法和旧产物。旧版投递目录仍可读取，无须搬迁。新建库从《资料分流》开始。

打开 Codex 说：

> 吸收投递箱里的新资料。先查已有笔记，把新增证据和冲突写回对应主题，告诉我还有哪些没读完。

扫描按入口分流。普通素材更新《处理清单》，标出同内容副本、版本变化和缺失文件。论文与课程目录也进入原有索引。按[资料吸收规则](guides/资料吸收规则.md)阅读后，助手用 `intake.py` 登记版本、阅读位置、笔记链接和处理依据。部分阅读保留在待办中。原件留在原位。没有后台监听，放入文件后需发起请求。

**升级**　先备份库，更新源码后从源码目录重新运行 `python3 study.py --vault "$VAULT" install`。安装器识别未经修改的已知旧版脚本并备份，保留自定义资料目录。遇到改过的脚本或同名规则时会停止，请先比较差异。安装后可在库根运行 `python3 StudyWeave/intake.py --help` 查看登记参数。

### 一门课怎么学

把教材和课件按课程放入 `Class/课程名/`。助手先检查目录，按先修关系排课，将教材位置、讲解、例题和项目应用串起来。每次先教一个节点，再根据实际作答调整路线。说“继续上次的课”可恢复最近的停点。

### 一篇论文怎么读

把文件放入 `Paper/`，或把已有文件夹加入 `StudyWeave/sources.json` 的 paper 数组。路径相对于知识库根目录。

|模式|一句话开始|
|---|---|
|速读|它解决什么问题？哪张图值得精读？|
|精读|用一个能手算的例子带我读方法，指出证据页，再考我。|
|专项研读|作者如何处理观测延迟？分别找假设、实现和实验。|
|文献调研|对比两篇论文的动作表示、训练条件和评价口径，说明还缺什么证据。|

## 本地工具

安装后从目标库根目录运行。Windows 可把 python3 改为 py -3。

```sh
python3 StudyWeave/study.py --vault . scan
python3 StudyWeave/study.py --vault . read 'Class/练习课.md' 1
python3 StudyWeave/study.py --vault . record course 运动观测 --source '练习课 §2' --point '延迟' --question '不同排队时间造成多大位置差？' --next '先换算时间单位'
```

- install 在目标库建立入口、课程和论文目录，复制脚本与五份规则。已有 AGENTS.md 在首次追加前备份至 StudyWeave/backup。重复安装不重复追加，遇到不同版本的规则会停下。新会话从目标库读取规则。
- scan 计算文件 SHA-256，按路径记录新增、内容变更、缺失与同内容副本。无法自动判断不同排版的两篇论文是否同一版本。原件不移动、不删除。带生成标记的索引页和停点列表会重建，个人笔记放在专题目录。
- read 支持 PDF 文件页、PPTX 内部幻灯片编号顺序、DOCX 正文、Markdown 与 UTF-8 文本。DOCX 和文本按一个单元读取。无内置 OCR，图表、批注、复杂公式和幻灯片自定义顺序需要回看原件。
- record 用 course 或 paper 分区，未答题不写掌握结论。作答后同时提供 --answer 和 --feedback。该命令会创建记录，请仅在实际学习或测试库中使用。
- 本地脚本不上传资料，也不常驻监听。放入文件后在 Codex 发起任务或手动 scan。模型处理材料需遵循所用服务的数据设置。开源代码与个人知识库请分开保存。

## 开发与致谢

在源码根运行 `python3 -m unittest discover -s tests`。测试使用临时目录，不触碰个人库。

工作流构思受到 [YunHDan/KnowledgeHub](https://github.com/YunHDan/KnowledgeHub) 启发。这里独立编写了规则、工具及示例。MIT 许可适用于本仓库原创内容，外部教材和论文各自保留原有权利。
