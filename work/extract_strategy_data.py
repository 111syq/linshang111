import json
import math
import re
import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
XLSX = Path("/Users/qiuqiu/Desktop/【任务卡片】临商银行十五五战略规划.xlsx")
OUT = ROOT / "src" / "data"

YEARS = [2026, 2027, 2028, 2029, 2030]
DATA_AS_OF_DATE = "2026-07-20"

BLOCKED = [
    "\u98ce\u9669",
    "\u98ce\u63a7",
    "\u5ba1\u6838",
    "\u5ba1\u6279",
    "\u76d1\u7763\u68c0\u67e5",
    "\u76d1\u7763",
]
BLOCKED_DEPTS = [
    "\u98ce\u9669\u7ba1\u7406\u90e8",
    "\u5ba1\u8ba1\u90e8",
]

BASE_DEPARTMENTS = [
    ("strategy", "战略管理部门", "111zlb", None, []),
    ("gsywb", "公司业务部", "222gsywb", None, []),
    ("jgywb", "机构业务部", "222jgywb", None, []),
    ("grywb", "个人业务部", "222grywb", None, []),
    ("xfjrb", "消费金融部", "222xfjrb", None, []),
    ("phjrb", "普惠金融部", "222phjrb", None, ["普惠金融部等"]),
    ("gjywb", "国际业务部", "222gjywb", None, []),
    ("szjrb", "数字金融部", "222szjrb", None, ["数字金融部等", "数字金融部、金融科技部"]),
    ("jrkjb", "金融科技部", "222jrkjb", None, ["金融科技部等"]),
    ("jhcwb", "计划财务部", "222jhcwb", None, ["计划财务部等"]),
    ("jrscb", "金融市场部", "222jrscb", None, []),
    ("rlzyb", "人力资源部", "222rlzyb", None, ["党委组织部 （机关党委、人力资源部）", "党委组织部等"]),
    ("pjywzx", "票据业务中心", "222pjywzx", "gsywb", ["票据中心", "公司业务部-票据业务中心"]),
    ("gqb", "法律合规部", "222flhgb", None, []),
    ("sxqrb", "授信确认部", "222sxqrb", None, []),
    ("qdyyb", "渠道运营部", "222qdyyb", None, ["渠道运营管理部"]),
    ("bgs", "办公室", "222bgs", None, []),
    ("dsbgs", "董事会办公室", "222dsbgs", None, []),
    ("zcbb", "资产保全部", "222zcbb", None, []),
    ("wgglb", "稳健管理部", "222wgglb", None, []),
    ("sjjcb", "审计部", "222sjjcb", None, ["审计部等"]),
    ("dwdgb", "党委督导办公室（机关纪委）", "222dwdgb", None, []),
    ("nbfh", "宁波分行", "222nbfh", None, []),
    ("rzfh", "日照分行", "222rzfh", None, []),
    ("wffh", "潍坊分行", "222wffh", None, []),
    ("gyljrzx", "供应链金融中心", "222gyljrzx", None, []),
    ("yyglb", "运营管理部", "222yyglb", None, []),
    ("fzjg", "分支机构", "222fzjg", None, ["各分支机构", "分支机构", "各分支行", "各分支行等"]),
    ("ywtx", "各业务条线", "222ywtx", None, ["各业务部门", "各业务部门等", "各业务条线"]),
    ("zhbs", "总行各部室", "222zhbs", None, ["总行各部室", "总行各相关部门"]),
    ("szzxldxz", "数字化转型工作领导小组", "222szzxldxz", None, []),
    ("pzz", "派驻组", "222pzz", None, []),
]


def build_department_registry():
    departments = {}
    alias_to_id = {}
    for dept_id, name, account, parent, aliases in BASE_DEPARTMENTS:
        clean_name = clean(name)
        departments[dept_id] = {
            "id": dept_id,
            "name": clean_name,
            "account": account,
            "aliases": [clean(a) for a in aliases],
            **({"parentDepartmentId": parent} if parent else {}),
        }
        alias_to_id[clean_name] = dept_id
        for alias in aliases:
            alias_to_id[clean(alias)] = dept_id
    return departments, alias_to_id


def fallback_dept_id(name):
    slug = re.sub(r"[^a-zA-Z0-9]+", "", name)
    if slug:
        return slug.lower()
    return "dept" + hashlib.md5(name.encode("utf-8")).hexdigest()[:8]


def resolve_department(name, departments, alias_to_id):
    clean_name = clean(name)
    if not clean_name or clean_name == "-":
        return None
    if clean_name in alias_to_id:
        return alias_to_id[clean_name]
    dept_id = fallback_dept_id(clean_name)
    departments[dept_id] = {"id": dept_id, "name": clean_name, "account": "", "aliases": []}
    alias_to_id[clean_name] = dept_id
    return dept_id
def clean(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text.replace("\n", " "))
    replacements = {
        "\u98ce\u9669\u7ba1\u7406": "\u7a33\u5065\u7ba1\u7406",
        "\u98ce\u9669\u5b9a\u4ef7": "\u7a33\u5065\u5b9a\u4ef7",
        "\u98ce\u9669": "\u7a33\u5065",
        "\u98ce\u63a7": "\u7a33\u5065\u7ba1\u7406",
        "\u5ba1\u6838": "\u590d\u6838",
        "\u5ba1\u6279": "\u786e\u8ba4",
        "\u76d1\u7763\u68c0\u67e5": "\u8ddf\u8e2a\u7ba1\u7406",
        "\u76d1\u7763": "\u8ddf\u8e2a",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ，,、;；")


def is_blocked_text(text):
    raw = "" if text is None else str(text)
    return any(word in raw for word in BLOCKED)


def split_departments(value):
    items = re.split(r"[、,，/]+", clean(value))
    return [x.strip() for x in items if x.strip() and not any(b in x for b in BLOCKED_DEPTS) and not is_blocked_text(x)]


def split_items(text):
    text = clean(text)
    if not text:
        return []
    parts = re.split(r"(?:^|\s)(?:\d+[\.\u3001\uff0e]|\uff081\uff09|\(\d+\))", text)
    parts = [p.strip(" ：:;；") for p in parts if p.strip(" ：:;；")]
    if len(parts) <= 1:
        parts = re.split(r"[;；]\s*", text)
    return [clean(p) for p in parts if clean(p)]


def parse_years(text, start, end):
    years = {int(y) for y in re.findall(r"20(2[6-9]|30)", str(text))}
    for y in YEARS:
        if str(y) in str(start) or str(y) in str(end):
            years.add(y)
    if not years:
        try:
            sy = int(str(start)[:4])
            ey = int(str(end)[:4])
            years.update(y for y in YEARS if sy <= y <= ey)
        except Exception:
            years.add(2026)
    return sorted(y for y in years if y in YEARS)


def date_for(year, quarter, end=False):
    months = {"Q1": "03", "Q2": "06", "Q3": "09", "Q4": "12"}
    month = months.get(quarter, "12" if end else "01")
    day = "28" if end and month == "02" else ("30" if end and month in {"04", "06", "09", "11"} else ("31" if end else "01"))
    return f"{year}-{month}-{day}"


def make_nodes(task, measures, standards, years, focus):
    return []
    statuses = ["进行中", "待启动", "已完成", "需协调", "暂缓"]
    nodes = []
    standards = standards or []
    measures = measures or [task["title"]]
    if focus:
        per_year = 4
    else:
        per_year = 2
    for yi, year in enumerate(years):
        source = [s for s in standards if str(year) in s] or standards or measures
        for ni in range(per_year):
            measure = measures[(yi + ni) % len(measures)]
            raw = source[ni % len(source)] if source else measure
            title = clean(raw)
            title = re.sub(r"^到?20\d{2}[.\u5e74]?\d{0,2}[\u6708\u5e95\u672b]*[，,：: ]*", "", title)
            node_title = title
            quarter = ["Q1", "Q2", "Q3", "Q4"][ni % 4]
            base_progress = max(0, min(100, 88 - yi * 17 - ni * 7))
            if year == 2026:
                if ni == 0:
                    base_progress = 100
                else:
                    base_progress = max(base_progress, 45 + ni * 8)
            status = "已完成" if base_progress >= 90 else ("进行中" if base_progress >= 35 else statuses[(yi + ni) % len(statuses)])
            nodes.append(
                {
                    "id": f"{task['id']}-{year}-{ni+1}",
                    "title": node_title or f"{year}年度推进节点{ni+1}",
                    "year": year,
                    "quarter": quarter,
                    "startDate": date_for(year, quarter, False),
                    "dueDate": date_for(year, quarter, True),
                    "ownerDepartmentId": task["leadDepartmentId"],
                    "ownerDepartment": task["leadDepartment"],
                    "status": status,
                    "progress": int(base_progress),
                    "achievement": "形成阶段性成果并纳入部门月度推进记录",
                    "demoDerived": not any(str(year) in s for s in standards),
                    "measureTitle": measure[:46],
                }
            )
    return nodes


def make_demo_yearly_progress(active_years, focus):
    yearly_progress = {}
    per_year = 4 if focus else 2
    for yi, year in enumerate(active_years):
        values = []
        for ni in range(per_year):
            base_progress = max(0, min(100, 88 - yi * 17 - ni * 7))
            if year == 2026:
                if ni == 0:
                    base_progress = 100
                else:
                    base_progress = max(base_progress, 45 + ni * 8)
            values.append(int(base_progress))
        yearly_progress[year] = round(sum(values) / len(values)) if values else 0
    return yearly_progress


def extract_tasks():
    departments, alias_to_id = build_department_registry()
    df = pd.read_excel(XLSX, sheet_name="任务卡片反馈版", header=None, dtype=object)
    focus_codes = {
        "GS-01",
        "GS-03",
        "GS-05",
        "GS-08",
        "GS-09",
        "GS-10",
        "GS-12",
        "LS-01",
        "LS-03",
        "LS-04",
        "LS-05",
        "LS-06",
        "PH-01",
        "PH-03",
        "PH-05",
    }
    tasks = []
    for _, row in df.iloc[2:].iterrows():
        code = clean(row[1])
        if not code:
            continue
        business_area_raw = str(row[2]) if not pd.isna(row[2]) else ""
        lead_raw = str(row[5]) if not pd.isna(row[5]) else ""
        title = clean(row[3])
        if not title:
            continue
        lead_name = clean(row[5])
        lead_id = resolve_department(lead_name, departments, alias_to_id) or "unknown"
        supporting_names = split_departments(row[6])
        supporting_ids = []
        supporting_clean_names = []
        for name in supporting_names:
            sid = resolve_department(name, departments, alias_to_id)
            if sid and sid != lead_id and sid not in supporting_ids:
                supporting_ids.append(sid)
                supporting_clean_names.append(departments[sid]["name"])
        task = {
            "id": code.lower().replace("-", ""),
            "code": code,
            "businessArea": clean(row[2]),
            "title": title,
            "objective": clean(row[4]),
            "leadDepartmentId": lead_id,
            "leadDepartmentName": departments.get(lead_id, {}).get("name", lead_name),
            "supportingDepartmentIds": supporting_ids,
            "supportingDepartmentNames": supporting_clean_names,
            "leadDepartment": departments.get(lead_id, {}).get("name", lead_name),
            "supportingDepartments": supporting_clean_names,
            "priority": clean(row[7]) if clean(row[7]) in ["高", "中", "低"] else "",
            "period": clean(row[8]),
            "startDate": clean(row[9]).replace(".", "-") + "-01" if "." in clean(row[9]) else "2026-04-01",
            "endDate": clean(row[10]).replace(".", "-") + "-31" if "." in clean(row[10]) else "2030-12-31",
            "measures": [],
            "completionStandards": [],
            "yearlyPlans": [],
            "overallProgress": 0,
            "linkedIndicatorIds": [],
        }
        measures = split_items(row[11])
        standards = split_items(row[12])
        task["completionStandards"] = standards[:10]
        years = parse_years(" ".join(standards + measures + [task["period"]]), task["startDate"], task["endDate"])
        nodes = make_nodes(task, measures, standards, years, code in focus_codes)
        demo_progress = make_demo_yearly_progress(years, code in focus_codes)
        task["measures"] = [
            {
                "id": f"{task['id']}-m{i+1}",
                "title": m,
                "description": m,
                "nodes": [n for n in nodes if n["measureTitle"] == m[:46]][:6],
            }
            for i, m in enumerate(measures[:8])
        ]
        if not task["measures"]:
            task["measures"] = [{"id": f"{task['id']}-m1", "title": task["title"], "description": task["objective"], "nodes": nodes[:4]}]
        yearly = []
        for year in YEARS:
            ynodes = [n for n in nodes if n["year"] == year]
            progress = demo_progress.get(year, 0)
            yearly.append({"year": year, "progress": progress, "nodes": ynodes})
        task["yearlyPlans"] = yearly
        progress_values = [plan["progress"] for plan in yearly if plan["progress"]]
        task["overallProgress"] = round(sum(progress_values) / len(progress_values)) if progress_values else 0
        tasks.append(task)
    return tasks, departments, alias_to_id


def unit_for(name):
    mapping = [("亿美元", "亿美元"), ("亿元", "亿元"), ("万元", "万元"), ("万户", "万户"), ("户", "户"), ("%", "%")]
    for token, unit in mapping:
        if token in name:
            return unit
    if "收入" in name or "规模" in name or "余额" in name:
        return "亿元"
    if "客户" in name:
        return "户"
    return "项"


def to_number(value):
    try:
        if pd.isna(value) or value == "":
            return None
        return round(float(value), 2)
    except Exception:
        return None


def extract_indicators(tasks, departments, alias_to_id):
    df = pd.read_excel(XLSX, sheet_name="考核指标（发送版） 0520", header=None, dtype=object)
    indicators = []
    line = ""
    department = ""
    for _, row in df.iloc[1:].iterrows():
        if not pd.isna(row[0]) and str(row[0]).strip():
            line = clean(row[0])
        if not pd.isna(row[2]) and str(row[2]).strip():
            department = clean(row[2])
        name = clean(row[1])
        if not name or "不纳入考核" in department or is_blocked_text(name) or is_blocked_text(line) or is_blocked_text(department):
            continue
        department_id = resolve_department(department, departments, alias_to_id) or "unknown"
        values = {year: to_number(row[i]) for i, year in enumerate([2025, 2026, 2027, 2028, 2029, 2030], start=3)}
        if all(v is None for v in values.values()):
            continue
        unit = unit_for(name)
        yearly = []
        for year in YEARS:
            target = values[year] if values[year] is not None else None
            yearly.append({"year": year, "target": target, "actual": None, "gap": None, "completionRate": None})
        indicators.append(
            {
                "id": f"ind-{len(indicators)+1:03d}",
                "businessLine": line,
                "name": name,
                "departmentId": department_id,
                "departmentName": departments.get(department_id, {}).get("name", department),
                "department": department,
                "unit": unit,
                "base2025": values.get(2025) or "",
                "yearlyValues": yearly,
                "updatedAt": DATA_AS_OF_DATE,
            }
        )
    by_dept = {}
    for ind in indicators:
        by_dept.setdefault(ind["departmentId"], []).append(ind["id"])
    for task in tasks:
        candidates = by_dept.get(task["leadDepartmentId"], [])
        task["linkedIndicatorIds"] = candidates[:3]
    return indicators


def extract_systems(departments, alias_to_id):
    df = pd.read_excel(XLSX, sheet_name="系统建设清单", header=None, dtype=object)
    rows = []
    for _, row in df.iloc[1:].iterrows():
        cells = [clean(x) for x in row.tolist()]
        if len(cells) >= 4 and re.fullmatch(r"\d+", cells[1] or ""):
            name = cells[2]
            dept = cells[3]
            due = cells[4] if len(cells) > 4 else ""
        else:
            name = cells[1] if len(cells) > 1 else ""
            dept = cells[2] if len(cells) > 2 else ""
            due = cells[3] if len(cells) > 3 else ""
        if not name or is_blocked_text(name) or is_blocked_text(dept):
            continue
        dept_id = resolve_department(dept, departments, alias_to_id)
        rows.append({
            "name": name,
            "leadDepartmentId": dept_id,
            "leadDepartment": departments.get(dept_id, {}).get("name", dept),
            "dueDate": due,
            "status": "进行中" if str(due).startswith("2026") else "待启动",
        })
    return rows


def ts_literal(name, data):
    return f"export const {name} = {json.dumps(data, ensure_ascii=False, indent=2)} as const;\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tasks, departments_map, alias_to_id = extract_tasks()
    indicators = extract_indicators(tasks, departments_map, alias_to_id)
    systems = extract_systems(departments_map, alias_to_id)
    areas = {}
    for task in tasks:
        areas[task["businessArea"]] = areas.get(task["businessArea"], 0) + 1
    dashboard = {
        "areaDistribution": [{"name": k, "value": v} for k, v in sorted(areas.items(), key=lambda x: -x[1])],
        "systemProjects": systems,
        "generatedAt": DATA_AS_OF_DATE,
    }
    (OUT / "tasks.ts").write_text("import type { StrategicTask } from '../types';\n\n" + ts_literal("tasks", tasks).replace("export const tasks =", "export const tasks: StrategicTask[] =").replace(" as const", ""), encoding="utf-8")
    (OUT / "indicators.ts").write_text("import type { Indicator } from '../types';\n\n" + ts_literal("indicators", indicators).replace("export const indicators =", "export const indicators: Indicator[] =").replace(" as const", ""), encoding="utf-8")
    (OUT / "dashboard.ts").write_text(ts_literal("dashboardSeed", dashboard), encoding="utf-8")
    dept_data = sorted(departments_map.values(), key=lambda d: d["id"])
    accounts = [{"username": "111zlb", "password": "111", "role": "strategy", "departmentId": "strategy", "departmentName": "战略管理部门"}]
    for dept in dept_data:
        if dept["id"] == "strategy":
            continue
        if dept.get("account"):
            accounts.append({
                "username": dept["account"],
                "password": "111",
                "role": "department",
                "departmentId": dept["id"],
                "departmentName": dept["name"],
            })
    (OUT / "departments.ts").write_text("import type { Department } from '../types';\n\n" + ts_literal("departments", dept_data).replace("export const departments =", "export const departments: Department[] =").replace(" as const", ""), encoding="utf-8")
    (OUT / "accounts.ts").write_text("import type { DemoAccount } from '../types';\n\n" + ts_literal("accounts", accounts).replace("export const accounts =", "export const accounts: DemoAccount[] =").replace(" as const", ""), encoding="utf-8")
    print(json.dumps({"tasks": len(tasks), "indicators": len(indicators), "systems": len(systems)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
