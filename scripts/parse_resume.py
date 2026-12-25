# -*- coding: utf-8 -*-
"""从简历文本提取全专业标签，每项附原文证据与置信度。仅依赖 Python 标准库。"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

# 覆盖文、理、工、医、经管、法、教育、艺术、农林等方向，不预设专业
SKILL_DICT = {
    "计算机/软件": ["Python", "Java", "C++", "C#", "Go", "Rust", "JavaScript", "TypeScript", "HTML", "CSS",
                 "React", "Vue", "Node.js", "Spring", "Django", "Flask", "SQL", "MySQL", "PostgreSQL",
                 "Redis", "MongoDB", "Linux", "Docker", "Git", "数据结构", "算法", "操作系统", "计算机网络",
                 "机器学习", "深度学习", "PyTorch", "TensorFlow", "NLP", "计算机视觉", "大语言模型", "LLM",
                 "RAG", "Agent", "自动化测试", "软件测试", "前端", "后端", "全栈", "嵌入式", "单片机",
                 "STM32", "ROS", "ROS2", "MATLAB", "Simulink"],
    "数据/金融": ["Excel", "数据透视表", "VBA", "Power BI", "Tableau", "SPSS", "R语言", "Stata", "Pandas",
                "NumPy", "数据清洗", "统计分析", "数学建模", "BI", "财务报表", "会计", "审计", "估值",
                "DCF", "Wind", "同花顺", "量化", "投资分析", "风险管理", "Excel建模", "PPT"],
    "机械/硬件/制造": ["SolidWorks", "AutoCAD", "Creo", "CATIA", "UG", "NX", "ANSYS", "Abaqus", "COMSOL",
                  "FEA", "有限元", "公差", "形位公差", "工程图", "BOM", "装配", "干涉检查", "轻量化",
                  "机械设计", "结构设计", "3D打印", "增材制造", "FDM", "BambuStudio", "CNC", "数控",
                  "注塑", "模具", "夹具", "工装", "非标", "减速器", "关节模组", "灵巧手", "机器人",
                  "PLC", "液压", "气动", "热力学", "流体力学", "传热学", "CAE", "CAM", "钣金"],
    "电子/电气/通信": ["电路", "模电", "数电", "PCB", "Altium", "Cadence", "Multisim", "示波器", "焊接",
                  "FPGA", "Verilog", "DSP", "信号处理", "通信原理", "5G", "射频", "天线", "传感器",
                  "电机", "伺服", "电源", "电力电子", "自动控制", "PID", "电气", "弱电", "强电"],
    "土木/建筑/能源": ["BIM", "Revit", "PKPM", "结构力学", "土力学", "混凝土", "钢结构", "工程造价",
                  "广联达", "碳排放", "新能源", "光伏", "储能", "电池", "化工原理", "过程装备", "传热"],
    "医药/生物/食品": ["临床", "医学", "药学", "生物", "分子生物学", "细胞培养", "PCR", "Western Blot",
                  "实验动物", "GMP", "医疗器械", "食品科学", "营养", "公共卫生", "流行病学"],
    "设计/内容/传媒": ["Figma", "Sketch", "Photoshop", "Illustrator", "Premiere", "After Effects", "Blender",
                  "C4D", "UI", "UX", "交互设计", "工业设计", "平面设计", "视频剪辑", "文案", "新媒体",
                  "公众号", "小红书", "运营", "策划", "用户研究", "AIGC"],
    "经管/法务/教育": ["市场营销", "商务拓展", "BD", "供应链", "采购", "物流", "人力资源", "招聘", "绩效",
                  "劳动法", "合同法", "合规", "法务", "知识产权", "专利", "教师资格证", "教案", "授课",
                  "班主任", "助教", "辅导", "翻译", "英语", "日语", "法语", "德语", "CET-4", "CET-6",
                  "雅思", "托福", "普通话"],
    "农林/材料/环境": ["材料力学", "高分子", "金属", "陶瓷", "复合材料", "热处理", "金相", "SEM", "XRD",
                  "环境工程", "水处理", "土壤", "农学", "园艺", "畜牧", "林业", "食品检测"],
}
SKILLS = sorted({s for group in SKILL_DICT.values() for s in group}, key=len, reverse=True)

CITIES = ["北京", "上海", "广州", "深圳", "杭州", "苏州", "成都", "武汉", "南京", "西安", "重庆", "天津",
          "长沙", "郑州", "青岛", "厦门", "东莞", "佛山", "珠海", "海口", "三亚", "沈阳", "大连", "合肥",
          "宁波", "无锡", "济南", "福州", "昆明", "贵阳", "南宁", "兰州", "哈尔滨", "长春", "石家庄",
          "太原", "南昌", "乌鲁木齐", "呼和浩特", "银川", "西宁", "拉萨", "常州", "南通", "温州", "嘉兴",
          "绍兴", "惠州", "中山", "泉州", "烟台", "潍坊", "徐州", "洛阳", "芜湖", "株洲", "绵阳", " remote", "远程"]

MAJOR_WORDS = ["机械设计制造及其自动化", "机械工程", "机械电子工程", "机电一体化", "智能制造", "机器人工程",
               "自动化", "电气工程及其自动化", "电子信息工程", "通信工程", "计算机科学与技术", "软件工程",
               "数据科学与大数据技术", "人工智能", "网络工程", "信息安全", "物联网工程", "数学与应用数学",
               "统计学", "物理学", "化学工程与工艺", "材料科学与工程", "高分子材料", "土木工程", "建筑学",
               "工程管理", "工程造价", "会计学", "财务管理", "金融学", "经济学", "工商管理", "市场营销",
               "国际经济与贸易", "法学", "社会工作", "汉语言文学", "新闻学", "传播学", "广告学", "英语",
               "日语", "视觉传达设计", "工业设计", "环境设计", "产品设计", "数字媒体艺术", "临床医学",
               "口腔医学", "药学", "护理学", "生物科学", "生物技术", "食品科学与工程", "农学", "园艺",
               "林学", "动物医学", "环境工程", "能源与动力工程", "新能源科学与工程", "航空航天工程",
               "车辆工程", "交通运输", "测绘工程", "地质工程", "矿物加工工程", "纺织工程", "轻化工程"]

DIRECTION_RULES = [
    ("软件开发", ["Python", "Java", "C++", "Go", "React", "Vue", "前端", "后端", "全栈", "Spring", "算法", "数据结构"]),
    ("算法/AI", ["机器学习", "深度学习", "PyTorch", "NLP", "计算机视觉", "LLM", "RAG", "Agent", "数学建模"]),
    ("数据/分析", ["SQL", "Excel", "Python", "Pandas", "SPSS", "Tableau", "Power BI", "统计分析", "BI", "数据清洗"]),
    ("机械/结构", ["SolidWorks", "AutoCAD", "Creo", "CATIA", "ANSYS", "有限元", "公差", "工程图", "BOM", "机械设计", "结构设计", "轻量化"]),
    ("3D打印/增材", ["3D打印", "增材制造", "FDM", "BambuStudio"]),
    ("机器人/硬件", ["机器人", "ROS", "STM32", "嵌入式", "PCB", "单片机", "伺服", "电机", "灵巧手", "关节模组"]),
    ("电子/电气", ["电路", "PCB", "FPGA", "Verilog", "电力电子", "自动控制", "PLC", "电气", "射频"]),
    ("产品/设计", ["Figma", "UI", "UX", "交互设计", "工业设计", "Photoshop", "Blender", "用户研究", "平面设计"]),
    ("运营/市场", ["运营", "新媒体", "市场营销", "文案", "策划", "BD", "商务拓展", "小红书", "公众号"]),
    ("财务/金融", ["会计", "审计", "财务报表", "估值", "量化", "投资分析", "金融学", "Wind"]),
    ("法务/合规", ["法学", "合同法", "劳动法", "合规", "法务", "知识产权", "专利"]),
    ("教育/教研", ["教师资格证", "教案", "授课", "助教", "辅导", "班主任"]),
    ("医药/生物", ["临床", "药学", "生物", "医疗器械", "GMP", "公共卫生", "细胞培养"]),
    ("土木/能源", ["BIM", "Revit", "工程造价", "土木工程", "钢结构", "新能源", "光伏", "储能", "化工原理"]),
    ("供应链/采购", ["供应链", "采购", "物流", "仓储"]),
    ("人力/行政", ["人力资源", "招聘", "绩效", "行政"]),
    ("传媒/内容", ["视频剪辑", "Premiere", "文案", "新闻学", "传播学", "AIGC", "新媒体"]),
    ("科研/学术", ["论文", "课题", "实验室", "科研", "SCI", "专利"]),
]


def collapse(s):
    return re.sub(r"\s+", " ", s or "").strip()


def snippet(text, start, end, width=90):
    lo = max(0, start - width // 3)
    hi = min(len(text), end + width * 2 // 3)
    return collapse(text[lo:hi])[:width]


def read_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".txt", ".md", ".markdown", ".csv"):
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.read(), ""
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml")
        root = ET.fromstring(xml)
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        paras = []
        for p in root.iter(ns + "p"):
            txt = "".join(t.text or "" for t in p.iter(ns + "t"))
            if txt.strip():
                paras.append(txt.strip())
        return "\n".join(paras), ""
    if ext == ".pdf":
        errs = []
        try:
            import fitz
            d = fitz.open(path)
            return "\n".join(pg.get_text("text") for pg in d), ""
        except Exception as e:
            errs.append("pymupdf:" + str(e)[:60])
        try:
            import pypdf
            r = pypdf.PdfReader(path)
            return "\n".join((p.extract_text() or "") for p in r.pages), ""
        except Exception as e:
            errs.append("pypdf:" + str(e)[:60])
        try:
            import pdfplumber
            with pdfplumber.open(path) as pdf:
                return "\n".join((p.extract_text() or "") for p in pdf.pages), ""
        except Exception as e:
            errs.append("pdfplumber:" + str(e)[:60])
        try:
            out = subprocess.check_output(["pdftotext", path, "-"], stderr=subprocess.DEVNULL)
            return out.decode("utf-8", "replace"), ""
        except Exception as e:
            errs.append("pdftotext:" + str(e)[:60])
        raise RuntimeError("PDF 无法直接提取文本（" + "; ".join(errs) +
                           "）。请先用 WorkBuddy 的 PDF 读取能力提取纯文本，再以 --text-file 传入。")
    if ext in (".html", ".htm"):
        from html.parser import HTMLParser
        class P(HTMLParser):
            def __init__(self):
                super().__init__()
                self.buf = []
            def handle_data(self, d):
                self.buf.append(d)
        p = P()
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            p.feed(f.read())
        return "\n".join(p.buf), ""
    raise RuntimeError("不支持的文件格式: " + ext + "（支持 .txt/.md/.docx/.pdf/.html，或 --text/--text-file）")


def one(pattern, text, group=1, conf="高"):
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    return {"value": m.group(group).strip(), "confidence": conf,
            "evidence": snippet(text, m.start(), m.end())}


RANGE = r"(20\d{2})[./年-]\d{1,2}\s*[-–—－~～至到]\s*(20\d{2})[./年-]\d{1,2}"


def edu_lines(text):
    """筛出教育背景行，排除出生年月等干扰行。"""
    out = []
    for line in (text or "").splitlines():
        ln = collapse(line)
        if not ln or re.search(r"出生|生日", ln):
            continue
        if re.search(r"教育|学历|就读|毕业|本科|学士|硕士|博士|大专|专科|大学|学院", ln):
            out.append(ln)
    return out


def extract(text):
    t = collapse(text)
    tags = {}
    lists = {}
    warnings = []
    lines = edu_lines(text)
    no_birth = "\n".join(ln for ln in (text or "").splitlines() if not re.search(r"出生|生日", ln))

    # 届别：显式届别 > 教育行起止区间 > 全文起止区间 > 预计毕业年 > 入学+学制推断
    gy = None
    m = re.search(r"(20\d{2})\s*届", t)
    if m:
        gy = {"value": int(m.group(1)), "confidence": "高", "evidence": snippet(t, m.start(), m.end())}
    if not gy:
        for ln in lines:
            m = re.search(RANGE, ln)
            if m:
                gy = {"value": int(m.group(2)), "confidence": "高",
                      "evidence": snippet(ln, m.start(), m.end(), width=120)}
                break
    if not gy:
        for ln in no_birth.splitlines():
            m = re.search(RANGE, ln)
            if m:
                gy = {"value": int(m.group(2)), "confidence": "中",
                      "evidence": snippet(ln, m.start(), m.end(), width=120)}
                break
    if not gy:
        m = re.search(r"(?:预计|将于)?\s*(20\d{2})\s*年\s*(?:6|7|5|12)?\s*月?\s*毕业", t)
        if m:
            gy = {"value": int(m.group(1)), "confidence": "中", "evidence": snippet(t, m.start(), m.end())}
    tags["grad_year"] = gy

    # 学历
    deg = None
    for pat, val in [(r"博士(?:研究生|学位)?", "博士"), (r"硕士(?:研究生|学位)?|研究生", "硕士"),
                     (r"本科|学士", "本科"), (r"大专|专科", "大专")]:
        m = re.search(pat, t)
        if m:
            deg = {"value": val, "confidence": "高", "evidence": snippet(t, m.start(), m.end())}
            break
    tags["degree"] = deg

    # 入学时间：优先教育行区间起点，排除出生年月
    tags["enrollment"] = None
    for ln in lines:
        m = re.search(RANGE, ln)
        if m:
            tags["enrollment"] = {"value": m.group(1), "confidence": "高",
                                  "evidence": snippet(ln, m.start(), m.end(), width=120)}
            break
    if not tags["enrollment"]:
        tags["enrollment"] = one(r"(20\d{2}[./年]\d{1,2})\s*[-–—－~～至到]?\s*(?:20\d{2})?", no_birth)

    # 若届别缺失，按入学 + 学历学制推断
    if not gy and tags["enrollment"] and deg:
        m = re.match(r"(20\d{2})", tags["enrollment"]["value"])
        years = {"大专": 3, "本科": 4, "硕士": 3, "博士": 4}.get(deg["value"], 4)
        if m:
            tags["grad_year"] = {"value": int(m.group(1)) + years, "confidence": "中",
                                 "evidence": "由入学年份与学制推断：" + tags["enrollment"]["evidence"]}
            warnings.append("届别由入学年份+学制推断，请务必人工确认")

    # 学校与学校层次
    sm = re.findall(r"[\u4e00-\u9fa5]{2,12}(?:大学|学院)", t)
    tags["school"] = {"value": sm[0], "confidence": "中", "evidence": snippet(t, t.find(sm[0]), t.find(sm[0]) + len(sm[0]))} if sm else None
    tags["school_tier"] = {"value": [x for x in ["985", "211", "双一流"] if x in t], "confidence": "中",
                           "evidence": "简历中明示" if any(x in t for x in ["985", "211", "双一流"]) else ""}
    if not tags["school_tier"]["value"]:
        tags["school_tier"] = None

    # 专业
    major = one(r"专业\s*[：:]\s*([\u4e00-\u9fa5A-Za-z/、与及]{2,30})", t)
    if not major:
        for mw in MAJOR_WORDS:
            pos = t.find(mw)
            if pos >= 0:
                major = {"value": mw, "confidence": "中", "evidence": snippet(t, pos, pos + len(mw))}
                break
    tags["major"] = major

    # 在读状态
    tags["status"] = {"value": "在读" if ("在读" in t or "在校" in t) else ("应届" if "应届" in t else ""),
                      "confidence": "中", "evidence": "简历关键词"} if ("在读" in t or "在校" in t or "应届" in t) else None

    # 到岗时间
    tags["availability"] = one(r"((?:\d{1,2}月(?:初|中|底|上旬|中旬|下旬)?|\d{4}[./-]\d{1,2}月?|随时|尽快|即刻)(?:起)?(?:可)?到岗)", t)
    if not tags["availability"]:
        tags["availability"] = one(r"(随时到岗|尽快到岗|即刻到岗)", t)

    # 可实习月数
    tags["months"] = one(r"(\d{1,2}\s*[-–~至到]\s*\d{1,2}|\d{1,2})\s*个月(?:以上)?", t)
    # 每周天数
    tags["days_per_week"] = one(r"(?:每周\s*(\d)\s*天|(\d)\s*天\s*/\s*周|(\d)\s*天每周)", t, group=0)
    if tags["days_per_week"]:
        dm = re.search(r"(\d)", tags["days_per_week"]["value"])
        tags["days_per_week"]["value"] = int(dm.group(1)) if dm else None

    # 城市
    lists["cities"] = []
    for c in CITIES:
        pos = t.find(c)
        if pos >= 0:
            lists["cities"].append({"value": c.strip(), "confidence": "中", "evidence": snippet(t, pos, pos + len(c))})

    # 技能（大小写不敏感匹配 ASCII，中文精确匹配）
    lists["skills"] = []
    low = t.lower()
    kept_spans = []
    for s in SKILLS:
        pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(s.lower()) + r"(?![A-Za-z0-9])") if re.match(r"^[A-Za-z0-9]", s) else None
        matches = list(pat.finditer(low)) if pat else list(re.finditer(re.escape(s.lower()), low))
        if not matches:
            continue
        # 剔除「轻量化」命中后「量化」这类纯子串误报
        if any(s.lower() in k.lower() for _, _, k in kept_spans) and all(
                any(a <= m.start() and m.end() <= b for a, b, _ in kept_spans) for m in matches):
            continue
        m = matches[0]
        kept_spans.append((m.start(), m.end(), s))
        lists["skills"].append({"value": s, "confidence": "高" if pat else "中",
                                "evidence": snippet(t, m.start(), m.end())})

    # 项目 / 竞赛 / 实习 / 获奖行
    lists["highlights"] = []
    for line in text.splitlines():
        ln = collapse(line)
        if 8 <= len(ln) <= 240 and any(k in ln for k in ["项目", "竞赛", "获奖", "一等奖", "二等奖", "论文", "专利", "实习", "科研", "作品集", "课题", "建模"]):
            lists["highlights"].append({"value": ln[:180], "confidence": "中", "evidence": ln[:180]})
        if len(lists["highlights"]) >= 8:
            break

    # 英语
    lists["english"] = []
    for pat, label in [(r" CET-?4 |四级", "CET-4"), (r" CET-?6 |六级", "CET-6"),
                       (r"雅思\s*(\d+(?:\.\d+)?)", "雅思"), (r"托福\s*(\d+)", "托福")]:
        m = re.search(pat, " " + t + " ", re.I)
        if m:
            lists["english"].append({"value": label, "confidence": "高", "evidence": snippet(t, m.start(), m.end())})

    # 方向建议（仅建议，用户可自由增删）
    skill_names = {s["value"] for s in lists["skills"]}
    major_name = tags["major"]["value"] if tags["major"] else ""
    hints = []
    for dname, kws in DIRECTION_RULES:
        hits = [k for k in kws if k in skill_names or k in major_name or k in t]
        if hits:
            hints.append({"value": dname, "reason": "命中 " + "、".join(hits[:4]), "hits": sorted(set(hits))})
    hints.sort(key=lambda x: -len(x["hits"]))
    lists["direction_hints"] = hints[:10]

    if not gy:
        warnings.append("未提取到届别，请手动填写")
    if not lists["skills"]:
        warnings.append("未命中已知技能词，请手动补充技能标签或直接输入岗位方向关键词")
    return {"extracted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "text_chars": len(text), "tags": tags, "lists": lists, "warnings": warnings}


def main():
    ap = argparse.ArgumentParser(description="简历标签提取（全专业，附证据）")
    ap.add_argument("--file", help="简历文件路径 .txt/.md/.docx/.pdf/.html")
    ap.add_argument("--text", help="直接传入简历纯文本")
    ap.add_argument("--text-file", help="已提取的简历纯文本文件")
    ap.add_argument("--out", required=True, help="输出 tags.json 路径")
    a = ap.parse_args()
    if a.text:
        text = a.text
        source = "pasted-text"
    elif a.text_file:
        text, _ = read_text(a.text_file)
        source = os.path.basename(a.text_file)
    elif a.file:
        text, _ = read_text(a.file)
        source = os.path.basename(a.file)
    else:
        ap.error("需要 --file / --text / --text-file 之一")
    if len(text.strip()) < 30:
        print("ERROR: 文本过短，无法提取标签", file=sys.stderr)
        return 2
    result = extract(text)
    result["source"] = source
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("TAGS ->", a.out)
    print("届别:", (result["tags"]["grad_year"] or {}).get("value", "未提取"),
          "| 学历:", (result["tags"]["degree"] or {}).get("value", "未提取"),
          "| 技能:", len(result["lists"]["skills"]),
          "| 方向建议:", len(result["lists"]["direction_hints"]))
    for w in result["warnings"]:
        print("WARN:", w, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
