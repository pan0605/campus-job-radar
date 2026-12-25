# -*- coding: utf-8 -*-
"""把提取的标签转成用户勾选后的 profile.json（唯一配置源）。"""
import argparse
import json
import os
import sys

DEFAULT_EXCLUDE_INTERN = ["EHS", "安全认证", "产线操作", "设备保全", "纯质检", "装配岗",
                          "缴费", "扣证件", "异地培训"]
DEFAULT_EXCLUDE_CAMPUS = ["缴费", "扣证件", "异地培训"]
LIST_KEYS = {"cities", "directions", "skills", "exclude", "keywords"}
SIMPLE_KEYS = {"display_name", "mode", "grad_year", "degree", "enrollment", "status",
               "availability", "months", "days_per_week", "school", "major", "confirmed"}


def tv(tags, key):
    v = (tags.get("tags") or {}).get(key)
    return v.get("value") if isinstance(v, dict) else None


def build_draft(tags):
    lists = tags.get("lists") or {}
    dirs = [h["value"] for h in (lists.get("direction_hints") or [])][:4]
    skills = [s["value"] for s in (lists.get("skills") or [])][:20]
    cities = [c["value"] for c in (lists.get("cities") or [])][:6]
    return {
        "display_name": "我的岗位雷达",
        "mode": "intern",
        "grad_year": tv(tags, "grad_year"),
        "degree": tv(tags, "degree"),
        "enrollment": tv(tags, "enrollment"),
        "status": tv(tags, "status") or "",
        "school": (tv(tags, "school") or ""),
        "major": (tv(tags, "major") or ""),
        "availability": tv(tags, "availability") or "",
        "months": tv(tags, "months") or "",
        "days_per_week": tv(tags, "days_per_week") or "",
        "cities": cities,
        "directions": dirs,
        "skills": skills,
        "exclude": list(DEFAULT_EXCLUDE_INTERN),
        "keywords": [],
        "confirmed": False,
    }


def derive_keywords(profile):
    kws = []
    parts = []
    for d in (profile.get("directions") or []):
        parts += [x.strip() for x in str(d).replace("、", "/").split("/") if len(x.strip()) >= 2]
    for item in parts + (profile.get("skills") or []):
        s = str(item).strip()
        if s and s not in kws:
            kws.append(s)
    return kws[:16]


def show(tags, profile):
    print("=" * 64)
    print("简历标签勾选表（带 * 为已选入草稿，可自由增删）")
    print("=" * 64)
    for k in ["grad_year", "degree", "enrollment", "school", "major", "status",
              "availability", "months", "days_per_week"]:
        v = (tags.get("tags") or {}).get(k)
        if v:
            mark = "*" if profile.get(k) == v.get("value") else " "
            print(f" [{mark}] {k}: {v.get('value')}  (置信度 {v.get('confidence')} | 证据: {v.get('evidence','')[:70]})")
        else:
            print(f" [ ] {k}: 未提取（可手动填写）")
    for k, label in [("cities", "城市"), ("skills", "技能"), ("directions", "方向")]:
        items = (tags.get("lists") or {}).get("skills" if k == "skills" else
                                              "cities" if k == "cities" else "direction_hints") or []
        vals = [x["value"] for x in items]
        if k == "directions":
            vals = vals[:10]
        sel = profile.get(k) or []
        print(f"\n {label}（已选 {len(sel)}）：")
        for v in vals:
            print(f"   [{'*' if v in sel else ' '}] {v}")
    print("\n 排除词：", "、".join(profile.get("exclude") or []))
    print(" 模式：", "intern（日常实习）" if profile.get("mode") == "intern" else "campus（校招正式批）")
    print(" 关键词（自动生成）：", "、".join(profile.get("keywords") or derive_keywords(profile)))
    print("=" * 64)


def apply_select(profile, expr, mode="set"):
    if not expr:
        return
    for pair in expr.split(","):
        if "=" not in pair:
            continue
        k, v = pair.split("=", 1)
        k, v = k.strip(), v.strip()
        if k not in SIMPLE_KEYS | LIST_KEYS:
            print("WARN: 忽略未知字段", k, file=sys.stderr)
            continue
        if k in LIST_KEYS:
            vals = [x.strip() for x in v.split(";") if x.strip()]
            if mode == "add":
                cur = profile.setdefault(k, [])
                for x in vals:
                    if x not in cur:
                        cur.append(x)
            elif mode == "remove":
                profile[k] = [x for x in profile.get(k, []) if x not in vals]
            else:
                profile[k] = vals
        else:
            if k == "grad_year" and v.isdigit():
                profile[k] = int(v)
            elif k == "days_per_week" and v.isdigit():
                profile[k] = int(v)
            elif k == "confirmed":
                profile[k] = v.lower() in ("1", "true", "yes", "y")
            else:
                profile[k] = v


def main():
    ap = argparse.ArgumentParser(description="标签勾选确认，生成 profile.json")
    ap.add_argument("--tags", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--show", action="store_true", help="打印勾选表")
    ap.add_argument("--select", help="字段赋值，逗号分隔；列表用分号，如 directions=数据分析;运营,skills=Python;SQL")
    ap.add_argument("--add", help="向列表字段追加，格式同 --select")
    ap.add_argument("--remove", help="从列表字段移除，格式同 --select")
    ap.add_argument("--confirm", action="store_true", help="标记用户已确认，允许进入抓岗流程")
    a = ap.parse_args()
    with open(a.tags, encoding="utf-8") as f:
        tags = json.load(f)
    out_path = a.out
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as f:
            profile = json.load(f)
    else:
        profile = build_draft(tags)
    apply_select(profile, a.select, "set")
    apply_select(profile, a.add, "add")
    apply_select(profile, a.remove, "remove")
    if a.confirm:
        profile["confirmed"] = True
    if profile.get("mode") == "campus" and not a.select and not profile.get("exclude"):
        profile["exclude"] = list(DEFAULT_EXCLUDE_CAMPUS)
    if not profile.get("keywords"):
        profile["keywords"] = derive_keywords(profile)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    if a.show:
        show(tags, profile)
    print("PROFILE ->", out_path, "| confirmed =", profile.get("confirmed"))
    if not profile.get("confirmed"):
        print("提示：用户勾选确认后再加 --confirm 进入抓岗流程", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
