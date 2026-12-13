# 美国儿童睡衣合规资料库与手册

这是一个美国儿童睡衣合规资料库，以及由它生成的单文件 HTML 手册。

- 在线手册：https://sappororonin.github.io/us-childrens-sleepwear-compliance/ （开通 GitHub Pages 后可用）
- 资料库（唯一内容来源）：[`kb/`](kb/)
- 手册成品（构建产物）：[`handbook/index.html`](handbook/index.html)

## 免责声明

本库是工作参考资料，**不构成法律意见**。法规会变，内容截至各文件写明的日期；一切以官方原文和律师意见为准。每条事实的核实程度以库内的状态标记为准（见下文“证据规则”）；💡 标记的内容属于编者个人判断，未经律师确认。

## 覆盖范围

- **覆盖：** 美国法律红线，即联邦法律法规和州法。计划内容：睡衣判定、阻燃测试与抽样、紧身服标签、CPSIA（铅、追踪标签、第三方测试、儿童产品证书）、FTC 纤维成分和护理标签；州法（Prop 65、儿童产品化学品申报、纺织品 PFAS、阻燃剂禁令）；召回、原产国标识、UFLPA；供应商文件审核清单和标签总表。
- **不覆盖：** 零售商、电商平台和品牌方自己的标准。它们在法律红线之上，各家不同，不纳入。

## 读者定位

美国品牌方的采购办（质量、产品安全、法律合规人员），用于审核供应商提交的儿童睡衣是否合规。

## 目录结构

```
README.md                 本说明
index.html, .nojekyll     GitHub Pages 入口（跳转到手册）
CLAUDE.md                 协作约定（工作方式、版权与保密规则、交接规则）
handbook/
  build_handbook.py       构建脚本：kb/*.md → handbook/index.html
  handbook.css, handbook.js  手册样式和交互
  index.html              构建产物，禁止手改
kb/
  README.md               资料库规则（证据规则、编号前缀、章节模板、版权与保密规则）
  00_project-status.md    项目进度表
  sources.md              来源登记表（唯一一张）
  90_open-questions.md    待查问题、待律师意见、待决定事项
  91_glossary.md          术语表
scripts/
  validate_kb.py          资料库校验脚本（只用 Python 标准库）
  kb_rules.py             编号规则，校验脚本和构建脚本共用
requirements.txt          构建依赖（版本固定）
.github/workflows/validate.yml  自动检查：每次推送和拉取请求时校验资料库并试构建
```

## 证据规则

完整规则见 [`kb/README.md`](kb/README.md)。要点：

1. **每条事实都有来源编号**（如 `FF-xx`、`CP-xx`），对应 `kb/sources.md` 来源登记表中的一行，写有等级、标题、官方链接、访问日期、条款号和原句摘录。
2. **来源分三级：**
   - A 级：一手法规或官方来源（eCFR、Federal Register、美国法典、CPSC 和 FTC 官网、各州立法和政府官网）。
   - B 级：权威二手来源（第三方实验室、律所解读、行业协会）。
   - C 级：新闻、论坛，只作线索，不用于法规条款本身。
3. **四档状态标记：** ✅ 已核对原文；🟡 仅二手来源或未复核；❓ 暂时查不到（记入 `kb/90_open-questions.md`，不推测）；💡 推理或建议（不是法规事实）。
4. **原件不入库：** 下载的法规、标准、报告原件（PDF、Excel、Word 等）不放进本仓库，来源表只写官方链接。ASTM、AATCC、ISO 等标准受版权保护，资料库只写条款号、数值和自己的话，不写页码。实验室报告只放去掉报告号和公司名后的要点。

## 本地构建手册

需要 Python 3.10 以上。在仓库根目录运行：

```
python -m pip install -r requirements.txt
python scripts/validate_kb.py
python handbook/build_handbook.py
```

- `validate_kb.py` 检查：来源编号都已登记、登记表有链接和访问日期、登记了的来源都有引用、没有本地路径和下载件引用、内部链接有效、❓ 在 `kb/90_open-questions.md` 中有对应、每个文件写了“截至”日期、仓库里没有 PDF 等原件、没有报告号样式的字符串和零售商名称、标准引用不写页码。错误使退出码非零，警告只列出。
- `build_handbook.py` 把 `kb/` 下的 Markdown 生成为 `handbook/index.html`，并打印自检结果（坏链接、未登记的来源编号、章节模板顺序等）。
- **手册 HTML 是构建产物，禁止手改。** 改内容请改资料库，再重新构建并把 HTML 一起提交。依赖版本固定，同一份资料库重新构建，结果只有首页的“本文件生成”日期不同。
- 默认生成**公开版**（GitHub Pages 发布的就是这一版）：附录不收 `kb/00_project-status.md` 进度表，`kb/90_open-questions.md` 显示为“未决问题”，资料库里记录资料来路的工作说明渲染时改为中性措辞，事实、数值和来源编号不变；资料库 Markdown 本身不改。加 `--internal` 生成内部版，只在本地看，不要提交。
- `python handbook/build_handbook.py --check` 只检查不写文件：仓库里的 HTML 与资料库不一致（忽略生成日期）、有坏链接或有未登记的来源编号时，退出码为 1。

每次推送和拉取请求，GitHub Actions 会自动运行上面的校验和检查（`.github/workflows/validate.yml`），只检查，不部署。手册网站由 GitHub Pages 从 `main` 分支根目录直接发布。

## 报告错误

发现事实错误、链接失效或来源对不上，请在本仓库的 GitHub Issues 里提出，写明章节和小节、来源编号、你看到的官方原文链接。法规结论的修改以官方原文为准。

## 版权与许可

未另行声明前，本仓库内容保留所有权利。引用的美国联邦政府文本属公有领域；州法、标准和第三方资料的权利归各自权利人。
