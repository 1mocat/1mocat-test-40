#!/usr/bin/env python3
"""Build organization.json from the three source CSV files."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATUSES = {"Planning", "In Progress", "Testing", "Completed", "On Hold"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError(f"{path.name} has no header")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{path.name} contains a malformed row")
    return rows


def build_organization() -> dict[str, Any]:
    departments = read_csv(DATA_DIR / "departments.csv")
    employees = read_csv(DATA_DIR / "employees.csv")
    projects = read_csv(DATA_DIR / "projects.csv")
    department_ids = [row["id"] for row in departments]
    if len(set(department_ids)) != len(department_ids):
        raise ValueError("Department IDs must be unique")
    employee_ids = {row["id"] for row in employees}
    if len(employee_ids) != len(employees):
        raise ValueError("Employee IDs must be unique")

    employees_by_department: dict[str, list[dict[str, Any]]] = {key: [] for key in department_ids}
    projects_by_department: dict[str, list[dict[str, Any]]] = {key: [] for key in department_ids}
    for row in employees:
        department_id = row["department_id"]
        if department_id not in employees_by_department:
            raise ValueError(f"Employee {row['id']} references unknown department {department_id}")
        years = int(row["years_of_service"])
        if years < 0:
            raise ValueError(f"Employee {row['id']} has negative years_of_service")
        skills = [skill.strip() for skill in row["skills"].split(";") if skill.strip()]
        if not skills:
            raise ValueError(f"Employee {row['id']} has no skills")
        employees_by_department[department_id].append({
            "id": row["id"], "name": row["name"], "position": row["position"],
            "skills": skills, "years_of_service": years,
        })

    for row in projects:
        department_id = row["department_id"]
        if department_id not in projects_by_department:
            raise ValueError(f"Project {row['name']} references unknown department {department_id}")
        if row["status"] not in STATUSES:
            raise ValueError(f"Project {row['name']} has unknown status {row['status']}")
        deadline = date.fromisoformat(row["deadline"]).isoformat()
        members = [member.strip() for member in row["member_ids"].split(";") if member.strip()]
        unknown = set(members) - employee_ids
        if unknown:
            raise ValueError(f"Project {row['name']} references unknown employees: {', '.join(sorted(unknown))}")
        projects_by_department[department_id].append({
            "name": row["name"], "status": row["status"], "members": members, "deadline": deadline,
        })

    department_objects = []
    budgets: list[float] = []
    all_employees: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    skill_counts: Counter[str] = Counter()
    department_sizes: dict[str, int] = {}
    for row in departments:
        budget = float(row["budget"])
        if budget < 0:
            raise ValueError(f"Department {row['id']} has a negative budget")
        department_employees = employees_by_department[row["id"]]
        if len(department_employees) < 2:
            raise ValueError(f"Department {row['id']} must have at least two employees")
        department_projects = projects_by_department[row["id"]]
        department_objects.append({
            "id": row["id"], "name": row["name"], "budget": budget,
            "employees": department_employees, "projects": department_projects,
        })
        budgets.append(budget)
        all_employees.extend(department_employees)
        department_sizes[row["name"]] = len(department_employees)
        for employee in department_employees:
            skill_counts.update(employee["skills"])
        status_counts.update(project["status"] for project in department_projects)

    return {
        "metadata": {
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "generator": "orgjson/generate_organization.py",
        },
        "organization": {
            "name": "Example Organization", "founded": "2000-01-01", "departments": department_objects,
        },
        "statistics": {
            "averageDepartmentBudget": sum(budgets) / len(budgets),
            "totalEmployees": len(all_employees),
            "skillDistribution": dict(sorted(skill_counts.items())),
            "departmentSizes": department_sizes,
            "projectStatusDistribution": dict(sorted(status_counts.items())),
            "averageYearsOfService": sum(person["years_of_service"] for person in all_employees) / len(all_employees),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=BASE_DIR / "organization.json")
    args = parser.parse_args()
    result = build_organization()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
