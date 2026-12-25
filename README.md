# Campus Job Radar · 全专业校招 / 实习岗位雷达

![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![WorkBuddy Skill](https://img.shields.io/badge/WorkBuddy-Skill-00C853)
![Zero Dependency](https://img.shields.io/badge/deps-stdlib%20only-lightgrey)
![Data: 校招宝](https://img.shields.io/badge/data-%E6%A0%A1%E6%8B%9B%E5%AE%9D-orange)

> 读简历 → 提标签 → **用户勾选确认** → 自动定可投范围 → 每日更新岗位 → 打分分级 → 跟进闭环。
> 不限专业、不限文理工科；全部 Python 标准库，零依赖、数据只在本机。

## 为什么做这个

求职工作台很多，但大多写死专业或只做「简历 ↔ 单条 JD 匹配」。这个技能把**用户的简历标签**变成唯一配置源：换一份简历、换一个专业，勾一次标签，整套岗位检索、硬门槛、评分和跟进规则全部跟着变。

## 安装

### 方式 A：装进 WorkBuddy（推荐）

**Windows PowerShell**

```powershell
git clone https://github.com/pan0605/campus-job-radar.git "$env:USERPROFILE\Desktop\campus-job-radar"
Copy-Item -Recurse -Force "$env:USERPROFILE\Desktop\campus-job-radar" "$env:USERPROFILE\.workbuddy\skills\campus-job-radar"
```

**macOS / Linux**

```bash
git clone https://github.com/pan0605/campus-job-radar.git /tmp/campus-job-radar
mkdir -p ~/.workbuddy/skills
cp -r /tmp/campus-job-radar ~/.workbuddy/skills/campus-job-radar
```

重启 WorkBuddy，对话里说「读我的简历，帮我建岗位雷达」即可触发。

### 方式 B：纯脚本使用（任意 Agent / 本地）

```bash
git clone https://github.com/pan0605/campus-job-radar.git
cd campus-job-radar
python tests/selftest.py          # 离线自测，不联网、不碰真实数据
```

### 可选：接入校招宝 MCP（免 Key 只读）

在 `~/.workbuddy/mcp.json` 的 `mcpServers` 中加入：

```json
"xiaozhaobao": {
  "url": "https://xiaozhaobao.com.cn/mcp",
  "type": "streamableHttp"
}
```

然后在连接器管理页 → 右上角「自定义连接器」→ 点 **Trust** 启用。6 个只读工具，引用数据时须保留「数据来源：校招宝」与原样 `ref` 站内链接。

## 三步跑通

```bash
# 1. 读简历提标签（证据+置信度）
python scripts/parse_resume.py --file resume.docx --out work/tags.json

# 2. 查看勾选表，按选择确认并写 work/profile.json（列表字段用分号分隔）
python scripts/profile_select.py --tags work/tags.json --out work/profile.json --show --select "mode=intern,grad_year=2028,degree=本科,directions=机械/结构;3D打印/增材,months=2-4" --confirm

# 3. 抓岗 + 筛选 + 生成工作台（或每日一键）
python scripts/daily_update.py --dir work
```

简历解析支持 `.txt` / `.md` / `.docx`（标准库），`.pdf` 在装有 `pymupdf` / `pypdf` / `pdfplumber` / `pdftotext` 时自动提取；否则由宿主 Agent 用 PDF 读取能力提取文本后通过 `--text` 传入。

## 功能清单

| 模块 | 能力 |
|---|---|
| 标签提取 | 届别、学历、学校、专业、在读状态、到岗时间、可实习月数、每周天数、城市、技能、项目/竞赛、英语、方向建议；每项附原文证据 |
| 用户勾选 | 标签不是自动生效，用户选中哪些才用哪些；支持自定义增删方向、技能、排除词 |
| 可投范围 | 届别四态（可投 / 可试 / 不符）、学历门槛、排除词、时长分档 T1/T2/T3（校招模式自动关闭时长门槛） |
| 岗位检索 | 校招宝开放 API（16 类关键词模板 + 用户标签派生），≥2s 限流、429 退避、署名与原文链接保留；支持 WebSearch 补充 JSON |
| 打分分级 | 基础 55 + 方向/技能命中 + 时效 + 时长，区间 50–95，S/A/B/C 四级 |
| 工作台 | 自包含 HTML；搜索、8 组筛选、4 种排序、6 个开关、表格/按层级/按方向/跟进看板四视图、本月截止面板、✓/✕/约面三态/备注、CSV 双向同步、打叉满 24h 隐藏 |
| 每日更新 | 追加不覆盖、不删行、新淘汰补打叉时间、自动重生成 HTML 并校验 |

## 开源边界与合规

- **只开源代码与虚构示例**，仓库不含任何真实简历、真实岗位清单或个人标记。
- 校招宝开放 API 授权：免费开放（含商业场景），须保留署名 `数据来源：校招宝（https://xiaozhaobao.com.cn）` 与对应站内链接；**禁止整库转载用于构建竞争性岗位数据库，禁止批量转售原始数据**。接口条款以 `https://xiaozhaobao.com.cn/api/open/v1/meta` 为准。
- 第三方来源岗位仅保存链接与必要摘要，标记「时效存疑」，投递前请到企业官网二次核验。
- 任何要求缴费、扣证件、异地培训的岗位均属诈骗，直接剔除。

## License

MIT — 见 [LICENSE](LICENSE)。
