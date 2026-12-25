# -*- coding: utf-8 -*-
"""通用硬门槛筛选、匹配度打分、22 列 CSV 追加（绝不改已有行/不删行）。"""
import argparse
import csv
import datetime
import io
import json
import os
import re
import sys

HEADER = ["公司", "岗位名称", "公司层级", "行业/方向", "主方向", "地点", "区域", "匹配度", "等级",
          "届别门槛", "截止/时效", "薪资", "关键匹配技能", "匹配理由", "投递建议", "来源", "可信度",
          "来源链接", "跟进勾选", "是否约面", "跟进备注", "打叉时间"]
ATTRIBUTION = "数据来源：校招宝（https://xiaozhaobao.com.cn）"
FRAUD = ["缴费", "押金", "扣证件", "扣押证件", "异地培训", "先交费", "培训贷"]
REGION_MAP = {
    "华南": ["广州", "深圳", "东莞", "佛山", "珠海", "海口", "三亚", "中山", "惠州", "泉州", "厦门", "南宁", "福州"],
    "华东": ["上海", "杭州", "苏州", "南京", "宁波", "无锡", "常州", "南通", "温州", "嘉兴", "绍兴", "合肥", "济南", "青岛", "烟台", "潍坊", "徐州", "芜湖", "南昌"],
    "华北": ["北京", "天津", "石家庄", "太原", "呼和浩特", "乌鲁木齐"],
    "华中": ["武汉", "长沙", "郑州", "洛阳", "株洲"],
    "西南": ["成都", "重庆", "昆明", "贵阳", "绵阳", "拉萨"],
    "西北": ["西安", "兰州", "银川", "西宁"],
    "东北": ["沈阳", "大连", "长春", "哈尔滨"],
}


def region_of(city):
    for r, cs in REGION_MAP.items():
        if any(c in (city or "") for c in cs):
            return r
    return "其他"


def parse_date(s):
    if not s:
        return None
    m = re.search(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})", str(s))
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def dir_parts(d):
    return [p.strip() for p in re.split(r"[/、|]", str(d)) if len(p.strip()) >= 2]


def grade(score):
    return "S" if score >= 88 else "A" if score >= 75 else "B" if score >= 60 else "C"


def duration_tier(text, profile):
    if profile.get("mode") == "campus":
        return "—"
    s = text or ""
    has_long = bool(re.search(r"6\s*个月|六个月|5\s*天\s*/\s*周|5天/周", s))
    has_flex = bool(re.search(r"3\s*[-~至到]\s*5\s*天|3\s*[-~至到]\s*4\s*天|3-5|3-4|4\s*天\s*/\s*周|3\s*天\s*/\s*周|3天/周|4天/周", s))
    if has_long and not has_flex:
        return "T3"
    if has_flex or re.search(r"3\s*[-~至到]\s*4\s*个月|3-4个月|2\s*[-~至到]\s*4\s*个月", s):
        return "T1"
    pm = str(profile.get("months") or "")
    pw = profile.get("days_per_week")
    if re.search(r"6|5", pm) or (pw and int(pw) >= 5):
        return "T3"
    return "T2"


def grad_check(gy_text, user_gy, degree_text, user_degree):
    """返回 (门槛文案, 是否不符, 是否可试)"""
    s = str(gy_text or "")
    deg = str(degree_text or "")
    if re.search(r"硕士|博士|研究生", deg) and user_degree in ("本科", "大专", ""):
        return "限硕士及以上（不符）", True, False
    strict_years = [int(y) for y in re.findall(r"20(\d{2})\s*届", s)]
    if strict_years and user_gy and strict_years != [user_gy % 100]:
        # 若明确写「及以后」「含28届」，仍可投
        if not re.search(r"及以后|及以上|含\d{2}届|不限", s):
            if re.search(r"优先", s):
                return "往届优先（可试）", False, True
            return "严格限" + "/".join(str(2000 + y) + "届" for y in strict_years) + "（不符）", True, False
    if re.search(r"及以后|应届生|应届毕业生|本科在读|在校生|不限届别", s):
        return (f"{user_gy}届及以后（{user_gy}届可投）" if user_gy else "应届/在读（可投）"), False, False
    if re.search(r"优先", s):
        return "往届优先（可试）", False, True
    if strict_years and user_gy and strict_years == [user_gy % 100]:
        return f"{user_gy}届可投", False, False
    return f"{user_gy}届可投（届别未限）" if user_gy else "届别未标注（可投）", False, False


def credibility_of(is_xzb, item, today):
    if is_xzb:
        dl = item.get("deadline")
        days = item.get("days_left")
        pub = parse_date(item.get("publish_date"))
        if days is not None and int(days) <= 0:
            return "已过期"
        if dl and parse_date(dl) and parse_date(dl) < today:
            return "已过期"
        if pub and (today - pub).days > 120:
            return "时效存疑"
        return "实证在招"
    c = (item.get("可信度") or "").strip()
    return c if c in ("实证在招", "官方渠道", "时效存疑", "已过期") else "时效存疑"


def _norm(item, is_xzb, profile, today):
    if is_xzb:
        comp = (item.get("company") or "").strip()
        pos = (item.get("position") or "").strip()
        city = (item.get("city") or "").strip()
        url = (item.get("url") or "").strip()
        edu = item.get("education") or ""
        gy = item.get("grad_year") or ""
        batch = item.get("batch") or ""
        dl = item.get("deadline")
        days = item.get("days_left")
        pub = item.get("publish_date") or ""
        summary = (item.get("summary") or "") + " " + (item.get("position_list") or "")
        source = ATTRIBUTION
        cred = credibility_of(True, item, today)
        deadline_txt = (f"截止 {dl}（剩 {days} 天）" if dl and days is not None and int(days) > 0
                        else (f"截止 {dl}" if dl else "滚动（需核验）"))
        salary = (item.get("salary") or "").strip()
        tier = (item.get("company_type") or "").strip()
        industry = "/".join(x for x in [item.get("industry"), batch] if x)
    else:
        comp = (item.get("公司") or item.get("company") or "").strip()
        pos = (item.get("岗位名称") or item.get("position") or "").strip()
        city = (item.get("地点") or item.get("city") or "").strip()
        url = (item.get("来源链接") or item.get("url") or "").strip()
        edu = item.get("学历") or item.get("education") or ""
        gy = item.get("届别") or item.get("grad_year") or ""
        batch = ""
        summary = " ".join(str(item.get(k) or "") for k in
                           ["描述", "关键技能", "匹配理由", "summary", "jd", "关键匹配技能"])
        source = (item.get("来源") or "第三方检索").strip()
        cred = credibility_of(False, item, today)
        deadline_txt = (item.get("截止/时效") or item.get("deadline") or "滚动（需核验）").strip()
        salary = (item.get("薪资") or item.get("salary") or "").strip()
        tier = (item.get("公司层级") or item.get("层级") or "").strip()
        industry = (item.get("行业/方向") or item.get("industry") or "").strip()
    return dict(comp=comp, pos=pos, city=city, url=url, edu=edu, gy=gy, batch=batch,
                deadline_txt=deadline_txt, salary=salary, summary=summary.strip(),
                source=source, cred=cred, tier=tier or "未标注", industry=industry or "未标注",
                days=item.get("days_left"), dl=item.get("deadline"), pub=pub if is_xzb else "")


def screen_one(n, is_xzb, profile, today):
    user_gy = profile.get("grad_year")
    user_deg = profile.get("degree") or ""
    exclude = [x for x in (profile.get("exclude") or []) if x]
    text = n["pos"] + " " + n["summary"]
    if not n["comp"] or not n["pos"] or not n["url"]:
        return None, "缺字段/链接"
    if n["cred"] == "已过期":
        return None, "已过期"
    if any(f in text for f in FRAUD):
        return None, "诈骗风险"
    if any(e.lower() in text.lower() for e in exclude):
        return None, "命中排除词"
    gy_txt, ineligible, maybe = grad_check(str(n["gy"]) + " " + str(n["batch"]), user_gy, n["edu"], user_deg)
    if ineligible:
        return None, "届别/学历不符"
    dirs = [d for d in (profile.get("directions") or []) if d]
    skills = [s for s in (profile.get("skills") or []) if s]
    low_text = text.lower()
    hit_dir = next((d for d in dirs if any(p.lower() in low_text for p in dir_parts(d))), "")
    hit_skills = [s for s in skills if s.lower() in text.lower()]
    score = 55
    if hit_dir:
        score += 9
    score += min(25, 4 * len(hit_skills))
    pub = parse_date(n["pub"])
    if pub:
        age = (today - pub).days
        if age <= 30:
            score += 6
        elif age <= 60:
            score += 4
    tier = duration_tier(text + " " + str(n["salary"]), profile)
    if tier == "T1":
        score += 5
    elif tier == "T3":
        score -= 6
    score = max(50, min(95, score))
    reason = []
    if hit_dir:
        reason.append(f"命中方向「{hit_dir}」")
    if hit_skills:
        reason.append("命中技能 " + "、".join(hit_skills[:6]))
    if not reason:
        reason.append("未直接命中已选标签，按基础分保留")
    reason.append(f"可信度：{n['cred']}")
    if n["cred"] == "时效存疑":
        reason.append("第三方转载或发布超 120 天，投递前请到企业官网二次核验")
    advice = "按确认标签匹配，投递前核对 JD 原文与截止日"
    if tier == "T1":
        advice = "时长与到岗口径匹配，优先投"
    elif tier == "T2":
        advice = "时长未标注，先与 HR 确认实习周期"
    elif tier == "T3":
        advice = "硬冲突：要求较长周期或满勤，谨慎投"
    if maybe:
        advice += "；届别为优先项，可试投"
    row = {
        "公司": n["comp"], "岗位名称": n["pos"], "公司层级": n["tier"],
        "行业/方向": n["industry"], "主方向": hit_dir or ("其他方向" if dirs else "未分类"),
        "地点": n["city"] or "未标注", "区域": region_of(n["city"]),
        "匹配度": score, "等级": grade(score), "届别门槛": gy_txt,
        "截止/时效": n["deadline_txt"], "薪资": n["salary"],
        "关键匹配技能": "、".join(hit_skills[:8]) or "—",
        "匹配理由": "；".join(reason), "投递建议": advice,
        "来源": n["source"], "可信度": n["cred"], "来源链接": n["url"],
        "跟进勾选": "", "是否约面": "", "跟进备注": "", "打叉时间": "",
    }
    return row, maybe


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description="通用筛选打分并追加 22 列 CSV")
    ap.add_argument("--raw", help="fetch_xzb.py 输出 raw.json")
    ap.add_argument("--extra", help="WebSearch 补充岗位 JSON（数组）")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--csv", required=True, help="现有清单 CSV（可不存在）")
    ap.add_argument("--out", help="输出 CSV，默认同 --csv")
    ap.add_argument("--keep-ineligible", action="store_true", help="保留届别不符岗位作关注清单")
    a = ap.parse_args()
    with open(a.profile, encoding="utf-8") as f:
        profile = json.load(f)
    if not profile.get("confirmed"):
        print("ERROR: profile.json 未确认（confirmed != true），请先让用户勾选标签", file=sys.stderr)
        return 2
    today = datetime.date.today()
    existing = read_csv(a.csv)
    keys = {(r.get("公司", "").strip(), r.get("岗位名称", "").strip(), r.get("地点", "").strip()) for r in existing}
    # 先给已有「淘汰」行补打叉时间，绝不覆盖已有值
    stamped = 0
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    for r in existing:
        if (r.get("跟进勾选") or "").strip() == "淘汰" and not (r.get("打叉时间") or "").strip():
            r["打叉时间"] = now
            stamped += 1
    candidates = []
    if a.raw:
        with open(a.raw, encoding="utf-8") as f:
            raw = json.load(f)
        for it in raw.get("items", []):
            u = it.get("url") or ""
            if "xiaozhaobao.com.cn/job/" in u and "ref=api&utm_source=api&utm_medium=ai_agent" not in u:
                continue  # 署名链接被篡改，拒绝入库
            candidates.append((it, True))
    if a.extra:
        with open(a.extra, encoding="utf-8") as f:
            extra = json.load(f)
        if isinstance(extra, dict):
            extra = extra.get("items", [])
        for it in extra:
            candidates.append((it, False))
    added, skipped = [], {}
    for it, is_xzb in candidates:
        n = _norm(it, is_xzb, profile, today)
        key = (n["comp"], n["pos"], n["city"] or "未标注")
        if key in keys:
            continue
        row, maybe = screen_one(n, is_xzb, profile, today)
        if row is None or (maybe and not a.keep_ineligible and row["届别门槛"].find("不符") >= 0):
            reason = "重复" if key in keys else (row or "不符")
            skipped[str(reason)[:40]] = skipped.get(str(reason)[:40], 0) + 1
            continue
        keys.add(key)
        added.append(row)
    out = a.out or a.csv
    write_csv(out, existing + added)
    print(f"CSV {out}: 原有 {len(existing)} + 新增 {len(added)} = {len(existing)+len(added)}；补打叉时间 {stamped}")
    if skipped:
        print("跳过摘要:", json.dumps(skipped, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
