# -*- coding: utf-8 -*-
"""离线端到端自测：虚构数据，不联网、不触碰真实简历与清单。"""
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
ASSETS = os.path.join(ROOT, "assets")


def run(script, args):
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + args,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise AssertionError(f"{script} 失败: {p.stdout}\n{p.stderr}")
    return p.stdout


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    d = tempfile.mkdtemp(prefix="cjr_test_")
    try:
        tags = os.path.join(d, "tags.json")
        prof = os.path.join(d, "profile.json")
        raw = os.path.join(d, "raw.json")
        extra = os.path.join(d, "extra.json")
        cpath = os.path.join(d, "岗位清单.csv")
        hpath = os.path.join(d, "岗位工作台.html")

        # 1. 简历标签提取（非机械专业）
        run("parse_resume.py", ["--file", os.path.join(ASSETS, "demo_resume.txt"), "--out", tags])
        t = json.load(open(tags, encoding="utf-8"))
        assert t["tags"]["grad_year"]["value"] == 2027, t["tags"]["grad_year"]
        assert t["tags"]["degree"]["value"] == "本科"
        assert "Python" in [x["value"] for x in t["lists"]["skills"]]
        assert "SQL" in [x["value"] for x in t["lists"]["skills"]]
        assert any(h["value"] == "数据/分析" for h in t["lists"]["direction_hints"])
        # 1b. 回归：出生年月干扰 + em dash 教育区间 + 技能子串误报
        fake = ("出生年月：2002年3月求职意向：结构实习生\n"
                "教育背景\n2024.09—2028.06  示例大学（211）  机械设计制造及其自动化  学士\n"
                "项目：SolidWorks 轻量化设计与 FDM 3D 打印，减重 31%\n")
        t2 = os.path.join(d, "tags_regression.json")
        run("parse_resume.py", ["--text", fake, "--out", t2])
        r2 = json.load(open(t2, encoding="utf-8"))
        assert r2["tags"]["grad_year"]["value"] == 2028, r2["tags"]["grad_year"]
        assert r2["tags"]["enrollment"]["value"] == "2024", r2["tags"]["enrollment"]
        assert "轻量化" in [x["value"] for x in r2["lists"]["skills"]]
        assert "量化" not in [x["value"] for x in r2["lists"]["skills"]]
        print("[OK] 1b 出生年月干扰/教育区间/子串误报回归")

        # 2. 用户勾选确认
        run("profile_select.py", ["--tags", tags, "--out", prof, "--show", "--confirm",
             "--select", "display_name=示例求职雷达,mode=intern,grad_year=2027,degree=本科,"
                         "directions=数据/分析;软件开发;算法/AI,skills=Python;SQL;Excel;Power BI;Pandas;PyTorch;数学建模,"
                         "months=3-4,days_per_week=4,availability=1月初"])
        p = json.load(open(prof, encoding="utf-8"))
        assert p["confirmed"] and p["grad_year"] == 2027 and "数据/分析" in p["directions"]
        print("[OK] 2 用户勾选确认 → profile.json")

        # 3. 构造校招宝风格 + 第三方补充数据
        today = datetime.date.today()
        future = (today + datetime.timedelta(days=45)).isoformat()
        recent = (today - datetime.timedelta(days=10)).isoformat()
        old = (today - datetime.timedelta(days=180)).isoformat()
        ref = "?ref=api&utm_source=api&utm_medium=ai_agent"
        items = [
            {"id": "1", "company": "示例数据科技", "position": "数据分析实习生", "city": "上海",
             "education": "本科", "grad_year": "2027届及以后", "batch": "实习", "industry": "互联网",
             "publish_date": recent, "deadline": future, "days_left": 45, "salary": "200-300元/天",
             "summary": "Python SQL Excel Power BI 数据清洗 3-4个月 4天/周",
             "url": "https://xiaozhaobao.com.cn/job/1" + ref},
            {"id": "2", "company": "示例算法实验室", "position": "机器学习实习生", "city": "杭州",
             "education": "本科", "grad_year": "不限", "batch": "实习", "industry": "人工智能",
             "publish_date": old, "deadline": future, "days_left": 45, "salary": "300元/天",
             "summary": "PyTorch Python 算法 6个月 5天/周",
             "url": "https://xiaozhaobao.com.cn/job/2" + ref},
            {"id": "3", "company": "过期公司", "position": "过期岗", "city": "北京",
             "education": "本科", "grad_year": "不限", "batch": "实习",
             "publish_date": recent, "deadline": (today - datetime.timedelta(days=1)).isoformat(),
             "days_left": -1, "summary": "Python", "url": "https://xiaozhaobao.com.cn/job/3" + ref},
            {"id": "4", "company": "限26届公司", "position": "仅限26届实习", "city": "上海",
             "education": "本科", "grad_year": "2026届", "batch": "实习",
             "publish_date": recent, "deadline": future, "days_left": 45,
             "summary": "Python SQL", "url": "https://xiaozhaobao.com.cn/job/4" + ref},
            {"id": "5", "company": "限硕士公司", "position": "算法研究实习", "city": "深圳",
             "education": "硕士", "grad_year": "不限", "batch": "实习",
             "publish_date": recent, "deadline": future, "days_left": 45,
             "summary": "Python", "url": "https://xiaozhaobao.com.cn/job/5" + ref},
            {"id": "6", "company": "诈骗公司", "position": "付费培训实习", "city": "广州",
             "education": "本科", "grad_year": "不限", "batch": "实习",
             "publish_date": recent, "deadline": future, "days_left": 45,
             "summary": "需先缴费并异地培训", "url": "https://xiaozhaobao.com.cn/job/6" + ref},
            {"id": "7", "company": "篡改链接公司", "position": "无署名实习", "city": "上海",
             "education": "本科", "grad_year": "不限", "batch": "实习",
             "publish_date": recent, "deadline": future, "days_left": 45,
             "summary": "Python", "url": "https://xiaozhaobao.com.cn/job/7"},
        ]
        json.dump({"items": items, "attribution": "数据来源：校招宝（https://xiaozhaobao.com.cn）"},
                  open(raw, "w", encoding="utf-8"), ensure_ascii=False)
        json.dump([
            {"公司": "示例官网企业", "岗位名称": "商业分析实习生", "地点": "深圳",
             "来源": "企业官网", "可信度": "官方渠道", "截止/时效": "滚动（需核验）",
             "薪资": "250元/天", "学历": "本科", "届别": "2027届及以后",
             "描述": "SQL Excel 数据分析 3-4个月 4天/周",
             "来源链接": "https://example.com/jobs/ba-intern"},
            {"公司": "示例转载站", "岗位名称": "BI实习生", "地点": "上海",
             "来源": "第三方转载", "可信度": "时效存疑", "截止/时效": "滚动（需核验）",
             "描述": "Power BI SQL Python", "来源链接": "https://example.com/jobs/bi-intern"},
        ], open(extra, "w", encoding="utf-8"), ensure_ascii=False)
        print("[OK] 3 构造测试数据")

        # 4. 筛选入库
        run("screen_jobs.py", ["--raw", raw, "--extra", extra, "--profile", prof, "--csv", cpath, "--out", cpath])
        rows = read_csv(cpath)
        assert len(rows[0]) == 22, len(rows[0])
        names = {(r["公司"], r["岗位名称"]) for r in rows}
        assert len(rows) == 4, names
        assert ("示例数据科技", "数据分析实习生") in names
        assert ("示例官网企业", "商业分析实习生") in names
        assert ("示例转载站", "BI实习生") in names
        for r in rows:
            assert r["来源链接"].strip()
            if "xiaozhaobao.com.cn/job/" in r["来源链接"]:
                assert "数据来源：校招宝（https://xiaozhaobao.com.cn）" in r["来源"]
                assert "ref=api&utm_source=api&utm_medium=ai_agent" in r["来源链接"]
        assert not [r for r in rows if r["公司"] in ["过期公司", "限26届公司", "限硕士公司", "诈骗公司", "篡改链接公司"]]
        print("[OK] 4 硬门槛/署名/打分/22列入库")

        # 5. 标记往返与 24h 隐藏
        rows[0]["跟进勾选"] = "通过"
        rows[0]["是否约面"] = "已约面"
        rows[0]["跟进备注"] = "测试备注"
        rows[1]["跟进勾选"] = "淘汰"
        rows[1]["打叉时间"] = (datetime.datetime.now() - datetime.timedelta(hours=25)).strftime("%Y-%m-%d %H:%M")
        with open(cpath, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        run("workbench.py", ["--csv", cpath, "--profile", prof, "--out", hpath])
        html = open(hpath, encoding="utf-8").read()
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html, re.S)
        assert len(scripts) >= 1
        assert 'hidden(r)' in html and 'function importCsv' in html
        jsp = os.path.join(d, "check.js")
        open(jsp, "w", encoding="utf-8").write("\n".join(scripts))
        if shutil.which("node"):
            cp = subprocess.run(["node", "--check", jsp], capture_output=True, text=True)
            assert cp.returncode == 0, cp.stderr[:400]
        os.remove(jsp)
        print("[OK] 5 工作台生成 + 内联 JS node --check")

        # 6. daily_update --no-fetch：标记零变化 + 隐藏统计 + 行数不减
        run("daily_update.py", ["--dir", d, "--no-fetch"])
        after = read_csv(cpath)
        assert len(after) == 4
        assert after[0]["跟进勾选"] == "通过" and after[0]["是否约面"] == "已约面" and after[0]["跟进备注"] == "测试备注"
        assert after[1]["跟进勾选"] == "淘汰" and after[1]["打叉时间"] == rows[1]["打叉时间"]
        print("[OK] 6 每日更新铁律（不改标记/不覆盖打叉时间/不删行）")
        print("\nALL SELFTESTS PASSED")
        return 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
