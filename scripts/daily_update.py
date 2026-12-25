# -*- coding: utf-8 -*-
"""每日一键更新：抓取 → 筛选追加 → 打叉留痕 → 重生工作台 → 校验。"""
import argparse
import collections
import csv
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, args):
    cmd = [sys.executable, os.path.join(HERE, script)] + args
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(p.stdout)
    sys.stderr.write(p.stderr)
    if p.returncode != 0:
        raise RuntimeError(f"{script} 退出码 {p.returncode}")
    return p.stdout


def validate(csv_path, html_path, before_keys):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
        header = list(rows[0].keys()) if rows else []
    assert len(header) == 22, f"列数应为 22，实际 {len(header)}"
    assert not [r for r in rows if not (r.get("来源链接") or "").strip()], "来源链接存在空值"
    keys = [(r["公司"].strip(), r["岗位名称"].strip(), r["地点"].strip()) for r in rows]
    assert len(keys) == len(set(keys)), "公司+岗位名+地点存在重复键"
    assert before_keys <= set(keys), "已有行被删除"
    html = open(html_path, encoding="utf-8").read()
    scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html, re.S)
    js_tmp = csv_path + ".jscheck.js"
    with open(js_tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(scripts))
    try:
        p = subprocess.run(["node", "--check", js_tmp], capture_output=True, text=True)
        assert p.returncode == 0, "内联 JS 语法错误: " + p.stderr[:400]
    finally:
        if os.path.exists(js_tmp):
            os.remove(js_tmp)
    return rows, len(scripts)


def report(rows, added, hidden, profile):
    def eligible(r):
        return (r.get("可信度") in ("实证在招", "官方渠道") and
                "不符" not in (r.get("届别门槛") or ""))

    invest = [r for r in rows if eligible(r)]
    # 与 CSV「投递建议」同源，避免统计口径与入库分档打架
    tiers = collections.Counter()
    for r in invest:
        if profile.get("mode") == "campus":
            tiers["T1"] += 1
            continue
        advice = r.get("投递建议", "")
        if "硬冲突" in advice:
            tiers["T3"] += 1
        elif "时长与到岗口径匹配" in advice:
            tiers["T1"] += 1
        else:
            tiers["T2"] += 1
    print("=" * 60)
    print(f"今日新增 {added} 条 | 打叉满 24h 隐藏 {hidden} 条 | 清单总数 {len(rows)} 条")
    print(f"可投 {len(invest)} 条 | T1={tiers['T1']} T2={tiers['T2']} T3={tiers['T3']} | "
          f"时效存疑 {sum(r['可信度']=='时效存疑' for r in rows)} 条")
    print("可信度分布:", dict(collections.Counter(r["可信度"] for r in rows)))
    print("=" * 60)


def main():
    ap = argparse.ArgumentParser(description="每日岗位更新全流程")
    ap.add_argument("--dir", required=True, help="用户工作目录，含 profile.json")
    ap.add_argument("--extra", help="WebSearch 补充岗位 JSON")
    ap.add_argument("--no-fetch", action="store_true", help="跳过联网抓取（离线测试）")
    ap.add_argument("--keywords", help="覆盖抓取关键词（逗号分隔）")
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    profile_path = os.path.join(d, "profile.json")
    csv_path = os.path.join(d, "岗位清单.csv")
    html_path = os.path.join(d, "岗位工作台.html")
    raw_path = os.path.join(d, "raw.json")
    with open(profile_path, encoding="utf-8") as f:
        profile = json.load(f)
    assert profile.get("confirmed"), "请先让用户勾选确认 profile.json"
    before = []
    if os.path.exists(csv_path):
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            before = list(csv.DictReader(f))
    before_keys = {(r["公司"].strip(), r["岗位名称"].strip(), r["地点"].strip()) for r in before}
    before_marked = {tuple(r.get(k, "") for k in ["公司", "岗位名称", "跟进勾选", "是否约面", "跟进备注", "打叉时间"])
                     for r in before}
    if not a.no_fetch:
        fargs = ["--profile", profile_path, "--out", raw_path]
        if a.keywords:
            fargs += ["--keywords", a.keywords]
        if profile.get("mode") == "campus":
            fargs += ["--intern", "0", "--batch", "秋招"]
        run("fetch_xzb.py", fargs)
    sargs = ["--profile", profile_path, "--csv", csv_path, "--out", csv_path]
    if os.path.exists(raw_path):
        sargs += ["--raw", raw_path]
    if a.extra:
        sargs += ["--extra", a.extra]
    run("screen_jobs.py", sargs)
    run("workbench.py", ["--csv", csv_path, "--profile", profile_path, "--out", html_path])
    rows, _ = validate(csv_path, html_path, before_keys)
    after_marked = {tuple(r.get(k, "") for k in ["公司", "岗位名称", "跟进勾选", "是否约面", "跟进备注", "打叉时间"])
                    for r in rows}
    for tup in before_marked:
        assert tup in after_marked, f"已有标记被改动: {tup}"
    now = datetime.datetime.now()
    hidden = 0
    for r in rows:
        ts = (r.get("打叉时间") or "").strip()
        if ts:
            try:
                dt = datetime.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")
                if (now - dt).total_seconds() >= 86400:
                    hidden += 1
            except ValueError:
                pass
    report(rows, len(rows) - len(before), hidden, profile)
    return 0


if __name__ == "__main__":
    sys.exit(main())
