#!/usr/bin/env python3
"""Generate organization.json from CSV data according to schema.json."""

import csv
import json
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).parent
DATA_DIR = BASE / "data"
OUTPUT = BASE / "organization.json"

def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    # Load departments
    departments = {}
    for row in load_csv(DATA_DIR / "departments.csv"):
        departments[row["id"]] = {
            "id": row["id"],
            "name": row["name"],
            "budget": float(row["budget"]),
            "employees": [],
            "projects": [],
        }

    # Load employees
    all_employees = []
    for row in load_csv(DATA_DIR / "employees.csv"):
        emp = {
            "id": row["id"],
            "name": row["name"],
            "position": row["position"],
            "skills": [s.strip() for s in row["skills"].split(";") if s.strip()],
            "years_of_service": int(row["years_of_service"]),
        }
        dept_id = row["department_id"]
        if dept_id in departments:
            departments[dept_id]["employees"].append(emp)
        all_employees.append(emp)

    # Load projects
    for row in load_csv(DATA_DIR / "projects.csv"):
        proj = {
            "name": row["name"],
            "status": row["status"],
            "members": [m.strip() for m in row["member_ids"].split(";") if m.strip()],
            "deadline": row["deadline"],
        }
        dept_id = row["department_id"]
        if dept_id in departments:
            departments[dept_id]["projects"].append(proj)

    org_depts = list(departments.values())

    # Statistics
    total_employees = len(all_employees)
    avg_budget = (
        sum(d["budget"] for d in org_depts) / len(org_depts) if org_depts else 0
    )
    avg_years = (
        sum(e["years_of_service"] for e in all_employees) / total_employees
        if total_employees
        else 0
    )

    skill_dist = defaultdict(int)
    for e in all_employees:
        for skill in e["skills"]:
            skill_dist[skill] += 1

    dept_sizes = {d["name"]: len(d["employees"]) for d in org_depts}

    status_dist = defaultdict(int)
    for d in org_depts:
        for p in d["projects"]:
            status_dist[p["status"]] += 1

    # Build result
    result = {
        "metadata": {
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "generator": "orgjson-processor",
        },
        "organization": {
            "name": "Global Sports Tech",
            "founded": "2015-03-01",
            "departments": org_depts,
        },
        "statistics": {
            "averageDepartmentBudget": round(avg_budget, 2),
            "totalEmployees": total_employees,
            "skillDistribution": dict(skill_dist),
            "departmentSizes": dept_sizes,
            "projectStatusDistribution": dict(status_dist),
            "averageYearsOfService": round(avg_years, 2),
        },
    }

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")

    print(f"Generated {OUTPUT}")

if __name__ == "__main__":
    main()
