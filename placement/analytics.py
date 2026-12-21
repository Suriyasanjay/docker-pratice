"""Analytics service functions. All values are computed live from the DB."""
from collections import OrderedDict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Avg, Count, Max, Min, Q

from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
)


def _filter_students(qs, params):
    if params.get("passout_year"):
        qs = qs.filter(passout_year=params["passout_year"])
    if params.get("department"):
        qs = qs.filter(department=params["department"])
    if params.get("specialization"):
        qs = qs.filter(specialization=params["specialization"])
    if params.get("category"):
        qs = qs.filter(category=params["category"])
    if params.get("intellect"):
        qs = qs.filter(intellect=params["intellect"])
    return qs


def dashboard_stats(params=None):
    params = params or {}
    students = _filter_students(Student.objects.all(), params)
    total_students = students.count()
    student_ids = list(students.values_list("id", flat=True))

    placements = Placement.objects.filter(student_id__in=student_ids)
    placed_ids = set(placements.values_list("student_id", flat=True))
    placed = len(placed_ids)

    in_progress_ids = set(
        StudentApplication.objects.filter(
            student_id__in=student_ids, status__in=["Applied", "In Progress"]
        ).values_list("student_id", flat=True)
    ) - placed_ids
    in_progress = len(in_progress_ids)
    not_placed = max(total_students - placed - in_progress, 0)

    agg = placements.aggregate(avg=Avg("package"), high=Max("package"), low=Min("package"))
    return {
        "total_students": total_students,
        "total_companies": Company.objects.count(),
        "total_applications": StudentApplication.objects.filter(
            student_id__in=student_ids
        ).count(),
        "placed": placed,
        "in_progress": in_progress,
        "not_placed": not_placed,
        "placement_percentage": round(placed / total_students * 100, 2)
        if total_students
        else 0,
        "average_package": round(float(agg["avg"]), 2) if agg["avg"] else 0,
        "highest_package": float(agg["high"]) if agg["high"] else 0,
        "lowest_package": float(agg["low"]) if agg["low"] else 0,
    }


def monthly_placement(params=None):
    labels, data = [], []
    today = date.today().replace(day=1)
    months = []
    for i in range(11, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        months.append((y, m))
    for y, m in months:
        labels.append(date(y, m, 1).strftime("%b %Y"))
        data.append(
            Placement.objects.filter(
                placement_date__year=y, placement_date__month=m
            ).count()
        )
    return {"labels": labels, "data": data}


def department_placement(params=None):
    params = params or {}
    students = _filter_students(Student.objects.all(), params)
    depts = (
        students.values("department")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    labels, totals, placed = [], [], []
    for d in depts:
        labels.append(d["department"])
        totals.append(d["total"])
        placed.append(
            Placement.objects.filter(
                student__department=d["department"],
                student__in=students,
            ).count()
        )
    return {"labels": labels, "total": totals, "placed": placed}


def company_selection(params=None):
    rows = (
        Company.objects.annotate(
            selected=Count("applications", filter=Q(applications__status="Selected"))
        )
        .order_by("-selected")[:12]
    )
    return {
        "labels": [c.company_name for c in rows],
        "data": [c.selected for c in rows],
    }


def application_status(params=None):
    rows = (
        StudentApplication.objects.values("status")
        .annotate(c=Count("id"))
        .order_by("status")
    )
    return {
        "labels": [r["status"] for r in rows],
        "data": [r["c"] for r in rows],
    }


def category_placement(params=None):
    params = params or {}
    students = _filter_students(Student.objects.all(), params)
    labels, totals, placed = [], [], []
    for cat, _ in Student.CATEGORY_CHOICES:
        qs = students.filter(category=cat)
        total = qs.count()
        labels.append(cat)
        totals.append(total)
        placed.append(Placement.objects.filter(student__in=qs).count())
    return {"labels": labels, "total": totals, "placed": placed}


def intellect_placement(params=None):
    params = params or {}
    students = _filter_students(Student.objects.all(), params)
    groups = (
        students.values("intellect").annotate(total=Count("id")).order_by("-total")
    )
    labels, totals, placed = [], [], []
    for g in groups:
        name = g["intellect"] or "Not Set"
        labels.append(name)
        totals.append(g["total"])
        placed.append(
            Placement.objects.filter(
                student__in=students.filter(intellect=g["intellect"])
            ).count()
        )
    return {"labels": labels, "total": totals, "placed": placed}


def salary_distribution(params=None):
    buckets = OrderedDict(
        [
            ("<5 LPA", (0, 5)),
            ("5-8 LPA", (5, 8)),
            ("8-12 LPA", (8, 12)),
            ("12-18 LPA", (12, 18)),
            ("18-25 LPA", (18, 25)),
            ("25+ LPA", (25, 10000)),
        ]
    )
    labels, data = [], []
    for label, (lo, hi) in buckets.items():
        labels.append(label)
        data.append(
            Placement.objects.filter(package__gte=lo, package__lt=hi).count()
        )
    return {"labels": labels, "data": data}


def salary_analytics(params=None):
    agg = Placement.objects.aggregate(
        high=Max("package"), low=Min("package"), avg=Avg("package")
    )
    pkgs = sorted(Placement.objects.values_list("package", flat=True))
    median = 0
    if pkgs:
        n = len(pkgs)
        mid = n // 2
        median = (
            float(pkgs[mid])
            if n % 2
            else float((pkgs[mid - 1] + pkgs[mid]) / Decimal(2))
        )
    return {
        "highest": float(agg["high"]) if agg["high"] else 0,
        "lowest": float(agg["low"]) if agg["low"] else 0,
        "average": round(float(agg["avg"]), 2) if agg["avg"] else 0,
        "median": round(median, 2),
        "distribution": salary_distribution(params),
    }


def round_conversion(params=None):
    """Aggregate conversion per round number across all companies."""
    max_round = InterviewRound.objects.aggregate(m=Max("round_number"))["m"] or 0
    rows = []
    for n in range(1, max_round + 1):
        qs = StudentRound.objects.filter(interview_round__round_number=n)
        participants = qs.filter(
            status__in=["Attended", "Cleared", "Eliminated"]
        ).count()
        cleared = qs.filter(status="Cleared").count()
        eliminated = qs.filter(status="Eliminated").count()
        rows.append(
            {
                "round": f"Round {n}",
                "participants": participants,
                "cleared": cleared,
                "eliminated": eliminated,
                "conversion": round(cleared / participants * 100, 2)
                if participants
                else 0,
            }
        )
    return {
        "rows": rows,
        "labels": [r["round"] for r in rows],
        "conversion": [r["conversion"] for r in rows],
        "participants": [r["participants"] for r in rows],
        "cleared": [r["cleared"] for r in rows],
    }


def company_analytics(params=None):
    rows = Company.objects.annotate(
        applicants=Count("applications", distinct=True),
        selected=Count(
            "applications",
            filter=Q(applications__status="Selected"),
            distinct=True,
        ),
    ).order_by("-selected")
    out = []
    for c in rows:
        out.append(
            {
                "company": c.company_name,
                "job_role": c.job_role,
                "package": float(c.package),
                "applicants": c.applicants,
                "selected": c.selected,
                "selection_pct": round(c.selected / c.applicants * 100, 2)
                if c.applicants
                else 0,
            }
        )
    return {"companies_visited": rows.count(), "rows": out}
