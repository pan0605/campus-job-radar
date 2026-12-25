---
name: campus-job-radar
description: 全专业校招/实习岗位雷达。读取用户简历并提取届别、学历、专业、技能、项目、到岗与时长等标签，经用户勾选确认后自动生成可投范围，按确认的方向与关键词每日检索岗位、打分分级、追加到 22 列清单，并生成自包含筛选/跟进工作台。当用户提到「岗位雷达」「实习工作台」「校招工作台」「读简历判断能投什么」「提取简历标签」「每日岗位更新」「可投范围」「投递跟进」时使用。不限专业、不限文理工科。
---

# 全专业校招 / 实习岗位雷达

把一个简历变成一套可执行的求职流水线：**读简历 → 提标签 → 用户勾选确认 → 定可投范围 → 每日更新岗位 → 打分分级 → 跟进闭环**。

与通用求职工具不同：所有硬门槛都来自用户确认后的标签，**不预设任何专业方向**，机械、计算机、经管、法学、设计、医药、文科、农林全适配。

## 触发与边界

- 触发：用户要建岗位工作台、判断简历能投什么、按简历自动筛岗、每日更新岗位、跟进投递。
- 不做：不代投、不绕过验证码/登录/声明、不编造岗位或链接、不整库转载岗位数据、不上传用户简历到任何外部服务。
- 隐私：简历与清单只留在用户本机；公开仓库只放代码与虚构示例数据。

## 主流程（7 步，每步有确认门）

```
Step 1 读简历 → 提取标签（附证据与置信度）
Step 2 展示标签清单 → 用户勾选/增删 → 写入 profile.json【确认门 1】
Step 3 按标签生成可投范围与硬门槛 → 用户确认模式（实习 / 校招）【确认门 2】
Step 4 首次抓取岗位（校招宝开放 API 为主 + WebSearch 补充）
Step 5 去重、硬门槛过滤、打分分级、T1/T2/T3 分档 → 追加 22 列 CSV
Step 6 生成自包含 HTML 工作台（筛选 / 四视图 / 跟进 / CSV 双向同步）
Step 7 每日定时更新（不改已有行、不删行、淘汰打叉满 24h 隐藏）【确认门 3：定时开关】
```

详细规则、交互话术与异常处理见 `references/workflow.md`。

## 命令速查（全部 Python 标准库，无需 pip install）

在技能目录内执行，`<DIR>` 为用户的工作目录：

```bash
# ① 读简历提标签（支持 .txt/.md/.docx；.pdf 若本机有 fitz/pypdf/pdftotext 则自动提取，否则由 WorkBuddy 先读 PDF 再以 --text 传入）
python scripts/parse_resume.py --file resume.docx --out <DIR>/tags.json
python scripts/parse_resume.py --text "粘贴的简历正文" --out <DIR>/tags.json

# ② 生成标签勾选表 + profile 草稿；用户在对话中勾选/修改后写回 profile.json
python scripts/profile_select.py --tags <DIR>/tags.json --out <DIR>/profile.json --show

# ③ 抓取岗位（关键词由 profile 自动生成，也可 --keywords 覆盖）
python scripts/fetch_xzb.py --profile <DIR>/profile.json --out <DIR>/raw.json

# ④ 筛选打分并追加 22 列 CSV（可另传 WebSearch 补充结果 --extra extra.json）
python scripts/screen_jobs.py --raw <DIR>/raw.json --profile <DIR>/profile.json \
  --csv <DIR>/岗位清单.csv --out <DIR>/岗位清单.csv

# ⑤ 生成工作台 HTML
python scripts/workbench.py --csv <DIR>/岗位清单.csv --profile <DIR>/profile.json \
  --out <DIR>/岗位工作台.html

# ⑥ 每日一键更新（抓取→筛选→追加→打叉补时间→重生 HTML→校验）
python scripts/daily_update.py --dir <DIR>

# ⑦ 离线自测（虚构数据，不联网）
python tests/selftest.py
```

## 硬规则（不可违反）

1. **确认门不可跳过**：不得在用户勾选标签前就生成可投范围或开始筛岗；标签缺失时降级为手动填写，不猜。
2. **来源合规**：使用校招宝开放 API 时，`来源` 字段必须写 `数据来源：校招宝（https://xiaozhaobao.com.cn）`，`来源链接` 必须原样保留 API 返回的 `url`（含 `?ref=api&utm_source=api&utm_medium=ai_agent`）；禁止整库转载构建竞争性岗位库、禁止转售原始数据。
3. **限流**：请求间隔 ≥2 秒，429 按 `Retry-After` 退避，最多重试 3 次；403 停止该关键词。
4. **数据铁律**：追加岗位时绝不修改已有行的「跟进勾选 / 是否约面 / 跟进备注」，绝不覆盖已有「打叉时间」，绝不删除任何 CSV 行。新「淘汰」行只在打叉时间为空时补当前时间；满 24h 仅从 HTML 隐藏，CSV 永久留痕。
5. **可信度**：校招宝 `deadline` 未过期且 `days_left>0` → 实证在招；`publish_date` 距今 >120 天 → 时效存疑；已过 deadline → 不入库。第三方转载一律「时效存疑」并提示到企业官网二次核验。
6. **诈骗剔除**：任何要求缴费、扣证件、异地培训的岗位直接剔除。
7. **不猜链接**：来源链接为空的岗位不入库；投递直达打不开时明确提示人工核验，不编造申请地址。

## 数据结构

- `tags.json`：`parse_resume.py` 输出，每个标签带 `value / confidence / evidence`。
- `profile.json`：用户确认后的唯一配置源，含 `mode`、`grad_year`、`degree`、`directions`、`skills`、`exclude`、`months`、`days_per_week`、`cities`、`keywords`。
- `岗位清单.csv`：固定 22 列，末四列为跟进状态。
- `岗位工作台.html`：自包含生成产物。
