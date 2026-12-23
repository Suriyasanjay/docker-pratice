import csv

import tablib
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

XLSX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def _dataset_response(dataset, filename, fmt):
    """Build a download response for a tablib Dataset as csv or xlsx.

    Uses tablib's stable .export() API. If xlsx support is unavailable
    (openpyxl not installed) it returns a clear, actionable message instead
    of an obscure AttributeError.
    """
    if fmt == "csv":
        resp = HttpResponse(dataset.export("csv"), content_type="text/csv")
        resp["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
        return resp
    try:
        content = dataset.export("xlsx")
    except Exception:  # noqa: BLE001 - missing xlsx format / openpyxl
        return HttpResponse(
            "Excel (.xlsx) export needs the 'openpyxl' package. "
            "Install it with:  pip install \"tablib[xlsx]\" openpyxl  "
            "then restart the server. You can also use the CSV export.",
            status=500,
            content_type="text/plain",
        )
    resp = HttpResponse(content, content_type=XLSX_CONTENT_TYPE)
    resp["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return resp

from . import analytics
from .forms import (
    CompanyForm,
    ImportForm,
    InterviewRoundForm,
    PlacementForm,
    StudentApplicationForm,
    StudentForm,
)
from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
    sync_application_from_rounds,
)
from .resources import PlacementResource, StudentResource


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid username or password.")
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
@login_required
def dashboard(request):
    ctx = {
        "stats": analytics.dashboard_stats(),
        "recent_applications": StudentApplication.objects.select_related(
            "student", "company"
        )[:8],
        "recent_placements": Placement.objects.select_related("student", "company")[:8],
        "round_conversion": analytics.round_conversion()["rows"],
    }
    return render(request, "dashboard/dashboard.html", ctx)


# --------------------------------------------------------------------------- #
# Students
# --------------------------------------------------------------------------- #
@login_required
def student_list(request):
    qs = Student.objects.all()
    search = request.GET.get("search", "").strip()
    if search:
        qs = qs.filter(
            Q(roll_no__icontains=search)
            | Q(name__icontains=search)
            | Q(email__icontains=search)
        )
    filters = {
        "department": request.GET.get("department", ""),
        "specialization": request.GET.get("specialization", ""),
        "passout_year": request.GET.get("passout_year", ""),
        "category": request.GET.get("category", ""),
        "intellect": request.GET.get("intellect", ""),
    }
    for field, value in filters.items():
        if value:
            qs = qs.filter(**{field: value})

    placement_status = request.GET.get("placement_status", "")
    if placement_status:
        placed_ids = Placement.objects.values_list("student_id", flat=True)
        prog_ids = StudentApplication.objects.filter(
            status__in=["Applied", "In Progress"]
        ).values_list("student_id", flat=True)
        if placement_status == "Placed":
            qs = qs.filter(id__in=placed_ids)
        elif placement_status == "In Progress":
            qs = qs.filter(id__in=prog_ids).exclude(id__in=placed_ids)
        elif placement_status == "Not Placed":
            qs = qs.exclude(id__in=placed_ids).exclude(id__in=prog_ids)

    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    ctx = {
        "page_obj": page,
        "search": search,
        "filters": filters,
        "placement_status": placement_status,
        "departments": Student.objects.values_list("department", flat=True).distinct(),
        "specializations": Student.objects.exclude(specialization="")
        .values_list("specialization", flat=True)
        .distinct(),
        "years": Student.objects.values_list("passout_year", flat=True)
        .distinct()
        .order_by("-passout_year"),
        "intellects": Student.objects.exclude(intellect="")
        .values_list("intellect", flat=True)
        .distinct(),
        "categories": [c[0] for c in Student.CATEGORY_CHOICES],
        "querystring": query.urlencode(),
        "import_form": ImportForm(),
    }
    return render(request, "students/list.html", ctx)


@login_required
def student_create(request):
    form = StudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save()
        messages.success(request, f"Student {student.roll_no} created.")
        return redirect("student_detail", pk=student.pk)
    return render(request, "students/edit.html", {"form": form, "title": "Add Student"})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    applications = student.applications.select_related("company").prefetch_related(
        "student_rounds__interview_round"
    )
    return render(
        request,
        "students/detail.html",
        {"student": student, "applications": applications},
    )


@login_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student updated.")
        return redirect("student_detail", pk=student.pk)
    return render(
        request,
        "students/edit.html",
        {"form": form, "title": f"Edit {student.roll_no}", "student": student},
    )


@login_required
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        roll = student.roll_no
        student.delete()
        messages.success(request, f"Student {roll} deleted.")
    return redirect("student_list")


@login_required
def student_import(request):
    if request.method == "POST":
        form = ImportForm(request.POST, request.FILES)
        if form.is_valid():
            f = request.FILES["file"]
            name = f.name.lower()
            try:
                if name.endswith(".csv"):
                    data = tablib.Dataset().load(
                        f.read().decode("utf-8"), format="csv"
                    )
                else:
                    data = tablib.Dataset().load(f.read(), format="xlsx")
            except Exception as exc:  # noqa: BLE001
                messages.error(request, f"Could not read file: {exc}")
                return redirect("student_list")

            resource = StudentResource()
            result = resource.import_data(data, dry_run=True, raise_errors=False)
            if result.has_errors() or result.has_validation_errors():
                errs = []
                for row in result.invalid_rows:
                    errs.append(f"Row {row.number}: {row.error_count} error(s)")
                for err in result.row_errors():
                    errs.append(f"Row {err[0]}: {err[1][0].error}")
                messages.error(
                    request,
                    "Import failed (invalid rows). " + " | ".join(errs[:8]),
                )
                return redirect("student_list")

            resource.import_data(data, dry_run=False, raise_errors=False)
            totals = result.totals
            messages.success(
                request,
                "Import complete — New: {new}, Updated: {upd}, "
                "Skipped/Duplicate: {skip}, Invalid: {inv}.".format(
                    new=totals.get("new", 0),
                    upd=totals.get("update", 0),
                    skip=totals.get("skip", 0),
                    inv=totals.get("invalid", 0) + totals.get("error", 0),
                ),
            )
    return redirect("student_list")


@login_required
def student_export(request):
    fmt = request.GET.get("format", "xlsx")
    dataset = StudentResource().export(Student.objects.all())
    return _dataset_response(dataset, "students", fmt)


STUDENT_IMPORT_COLUMNS = [
    "Roll No",
    "Name",
    "Department",
    "Specialization",
    "Passout Year",
    "Gender",
    "Category",
    "Intellect",
    "Email",
    "Phone",
    "OD Date",
    "Original Marksheet Received",
]


@login_required
def student_import_template(request):
    """Download an Excel template with the exact importable columns + sample rows."""
    dataset = tablib.Dataset(headers=STUDENT_IMPORT_COLUMNS)
    dataset.append(
        [
            "21CS101",
            "Aarav Sharma",
            "Computer Science",
            "AI/ML",
            "2025",
            "Male",
            "Outstanding",
            "High",
            "aarav@college.edu",
            "9876543210",
            "2025-01-15",
            "Yes",
        ]
    )
    dataset.append(
        [
            "21IT102",
            "Diya Verma",
            "Information Technology",
            "Cloud Computing",
            "2025",
            "Female",
            "Satisfactory",
            "Medium",
            "",
            "",
            "",
            "No",
        ]
    )
    return _dataset_response(dataset, "student_import_template", "xlsx")


# --------------------------------------------------------------------------- #
# Companies
# --------------------------------------------------------------------------- #
@login_required
def company_list(request):
    qs = Company.objects.annotate(
        applicants=Count("applications", distinct=True),
        selected=Count(
            "applications", filter=Q(applications__status="Selected"), distinct=True
        ),
    )
    search = request.GET.get("search", "").strip()
    if search:
        qs = qs.filter(company_name__icontains=search)
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "companies/list.html",
        {
            "page_obj": page,
            "search": search,
            "status": status,
            "statuses": [c[0] for c in Company.STATUS_CHOICES],
        },
    )


@login_required
def company_create(request):
    form = CompanyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        company = form.save()
        messages.success(request, f"Company {company.company_name} created.")
        return redirect("company_detail", pk=company.pk)
    return render(
        request, "companies/edit.html", {"form": form, "title": "Add Company"}
    )


@login_required
def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    rounds = company.rounds.all()
    applications = company.applications.select_related("student").prefetch_related(
        "student_rounds__interview_round"
    )
    selected = applications.filter(status="Selected")
    return render(
        request,
        "companies/detail.html",
        {
            "company": company,
            "rounds": rounds,
            "applications": applications,
            "selected": selected,
            "round_form": InterviewRoundForm(
                initial={"round_number": rounds.count() + 1}
            ),
        },
    )


@login_required
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk)
    form = CompanyForm(request.POST or None, instance=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Company updated.")
        return redirect("company_detail", pk=company.pk)
    return render(
        request,
        "companies/edit.html",
        {"form": form, "title": f"Edit {company.company_name}", "company": company},
    )


@login_required
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == "POST":
        name = company.company_name
        company.delete()
        messages.success(request, f"Company {name} deleted.")
    return redirect("company_list")


# ---- Interview rounds --------------------------------------------------- #
@login_required
def round_add(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    if request.method == "POST":
        form = InterviewRoundForm(request.POST)
        if form.is_valid():
            rnd = form.save(commit=False)
            rnd.company = company
            rnd.save()
            messages.success(request, f"Round '{rnd.round_name}' added.")
        else:
            messages.error(request, "Could not add round (duplicate round number?).")
    return redirect("company_detail", pk=company_pk)


@login_required
def round_edit(request, pk):
    rnd = get_object_or_404(InterviewRound, pk=pk)
    if request.method == "POST":
        form = InterviewRoundForm(request.POST, instance=rnd)
        if form.is_valid():
            form.save()
            messages.success(request, "Round updated.")
    return redirect("company_detail", pk=rnd.company_id)


@login_required
def round_delete(request, pk):
    rnd = get_object_or_404(InterviewRound, pk=pk)
    company_id = rnd.company_id
    if request.method == "POST":
        rnd.delete()
        messages.success(request, "Round deleted.")
    return redirect("company_detail", pk=company_id)


# --------------------------------------------------------------------------- #
# Applications
# --------------------------------------------------------------------------- #
@login_required
def application_list(request):
    qs = StudentApplication.objects.select_related("student", "company")
    search = request.GET.get("search", "").strip()
    if search:
        qs = qs.filter(
            Q(student__roll_no__icontains=search)
            | Q(student__name__icontains=search)
            | Q(company__company_name__icontains=search)
        )
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    company = request.GET.get("company", "")
    if company:
        qs = qs.filter(company_id=company)
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "applications/list.html",
        {
            "page_obj": page,
            "search": search,
            "status": status,
            "company": company,
            "statuses": [c[0] for c in StudentApplication.STATUS_CHOICES],
            "companies": Company.objects.all(),
        },
    )


@login_required
def application_create(request):
    form = StudentApplicationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        app = form.save()
        messages.success(request, "Application created.")
        return redirect("application_detail", pk=app.pk)
    return render(
        request,
        "applications/edit.html",
        {"form": form, "title": "Add Application"},
    )


@login_required
def application_detail(request, pk):
    app = get_object_or_404(
        StudentApplication.objects.select_related("student", "company"), pk=pk
    )
    rounds = app.student_rounds.select_related("interview_round").all()
    return render(
        request,
        "applications/detail.html",
        {"app": app, "rounds": rounds},
    )


@login_required
def application_edit(request, pk):
    app = get_object_or_404(StudentApplication, pk=pk)
    form = StudentApplicationForm(request.POST or None, instance=app)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Application updated.")
        return redirect("application_detail", pk=app.pk)
    return render(
        request,
        "applications/edit.html",
        {"form": form, "title": "Edit Application", "app": app},
    )


@login_required
def application_delete(request, pk):
    app = get_object_or_404(StudentApplication, pk=pk)
    if request.method == "POST":
        app.delete()
        messages.success(request, "Application deleted.")
    return redirect("application_list")


# --------------------------------------------------------------------------- #
# Interview Tracking
# --------------------------------------------------------------------------- #
@login_required
def interview_tracking(request):
    companies = Company.objects.all()
    company_id = request.GET.get("company") or request.POST.get("company")
    round_id = request.GET.get("round") or request.POST.get("round")
    company = Company.objects.filter(pk=company_id).first() if company_id else None
    rounds = company.rounds.all() if company else InterviewRound.objects.none()
    selected_round = (
        InterviewRound.objects.filter(pk=round_id).first() if round_id else None
    )

    if request.method == "POST" and selected_round and company:
        apps = company.applications.select_related("student")
        updated = 0
        for app in apps:
            status = request.POST.get(f"status_{app.id}")
            if not status:
                continue
            sr, _ = StudentRound.objects.get_or_create(
                application=app, interview_round=selected_round
            )
            sr.status = status
            sr.performance = request.POST.get(f"performance_{app.id}", "")
            sr.remarks = request.POST.get(f"remarks_{app.id}", "")
            if status in ("Attended", "Cleared", "Eliminated") and not sr.attended_date:
                sr.attended_date = timezone.now().date()
            sr.save()
            sync_application_from_rounds(app)
            updated += 1
        messages.success(request, f"Updated {updated} student round record(s).")
        return redirect(
            f"{request.path}?company={company.id}&round={selected_round.id}"
        )

    rows = []
    if company and selected_round:
        for app in company.applications.select_related("student"):
            sr = StudentRound.objects.filter(
                application=app, interview_round=selected_round
            ).first()
            rows.append(
                {
                    "app": app,
                    "student": app.student,
                    "status": sr.status if sr else "Not Attended",
                    "performance": sr.performance if sr else "",
                    "remarks": sr.remarks if sr else "",
                }
            )

    return render(
        request,
        "interviews/tracking.html",
        {
            "companies": companies,
            "company": company,
            "rounds": rounds,
            "selected_round": selected_round,
            "rows": rows,
            "status_choices": [s[0] for s in StudentRound.STATUS_CHOICES],
        },
    )


# --------------------------------------------------------------------------- #
# Placements
# --------------------------------------------------------------------------- #
@login_required
def placement_list(request):
    qs = Placement.objects.select_related("student", "company")
    dept = request.GET.get("department", "")
    year = request.GET.get("passout_year", "")
    company = request.GET.get("company", "")
    pkg_min = request.GET.get("pkg_min", "")
    pkg_max = request.GET.get("pkg_max", "")
    if dept:
        qs = qs.filter(student__department=dept)
    if year:
        qs = qs.filter(student__passout_year=year)
    if company:
        qs = qs.filter(company_id=company)
    if pkg_min:
        qs = qs.filter(package__gte=pkg_min)
    if pkg_max:
        qs = qs.filter(package__lte=pkg_max)
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "placements/list.html",
        {
            "page_obj": page,
            "departments": Student.objects.values_list(
                "department", flat=True
            ).distinct(),
            "years": Student.objects.values_list("passout_year", flat=True)
            .distinct()
            .order_by("-passout_year"),
            "companies": Company.objects.all(),
            "f": {
                "department": dept,
                "passout_year": year,
                "company": company,
                "pkg_min": pkg_min,
                "pkg_max": pkg_max,
            },
        },
    )


@login_required
def placement_create(request):
    form = PlacementForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Placement recorded.")
        return redirect("placement_list")
    return render(
        request, "placements/edit.html", {"form": form, "title": "Add Placement"}
    )


@login_required
def placement_edit(request, pk):
    placement = get_object_or_404(Placement, pk=pk)
    form = PlacementForm(request.POST or None, instance=placement)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Placement updated.")
        return redirect("placement_list")
    return render(
        request,
        "placements/edit.html",
        {"form": form, "title": "Edit Placement", "placement": placement},
    )


@login_required
def placement_delete(request, pk):
    placement = get_object_or_404(Placement, pk=pk)
    if request.method == "POST":
        placement.delete()
        messages.success(request, "Placement deleted.")
    return redirect("placement_list")


# --------------------------------------------------------------------------- #
# Analytics
# --------------------------------------------------------------------------- #
@login_required
def analytics_page(request):
    ctx = {
        "departments": Student.objects.values_list("department", flat=True).distinct(),
        "specializations": Student.objects.exclude(specialization="")
        .values_list("specialization", flat=True)
        .distinct(),
        "years": Student.objects.values_list("passout_year", flat=True)
        .distinct()
        .order_by("-passout_year"),
        "companies": Company.objects.all(),
        "categories": [c[0] for c in Student.CATEGORY_CHOICES],
        "intellects": Student.objects.exclude(intellect="")
        .values_list("intellect", flat=True)
        .distinct(),
    }
    return render(request, "analytics/analytics.html", ctx)


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
REPORT_DEFS = {
    "student_master": "Student Master Report",
    "placed": "Placed Students Report",
    "unplaced": "Unplaced Students Report",
    "company_placement": "Company-wise Placement Report",
    "department_placement": "Department-wise Placement Report",
    "salary": "Salary Report",
    "interview_round": "Interview Round Report",
    "application": "Student Application Report",
    "category_placement": "Category Placement Report",
    "intellect_placement": "Intellect Placement Report",
}


def _build_report(report_type, request):
    """Return (headers, rows) for the given report type honouring filters."""
    year = request.GET.get("passout_year", "")
    dept = request.GET.get("department", "")
    search = request.GET.get("search", "").strip()

    students = Student.objects.all()
    if year:
        students = students.filter(passout_year=year)
    if dept:
        students = students.filter(department=dept)
    if search:
        students = students.filter(
            Q(roll_no__icontains=search) | Q(name__icontains=search)
        )

    if report_type == "student_master":
        headers = ["Roll No", "Name", "Department", "Year", "Category", "Intellect", "Status"]
        rows = [
            [s.roll_no, s.name, s.department, s.passout_year, s.category, s.intellect, s.placement_status]
            for s in students
        ]
    elif report_type == "placed":
        placements = Placement.objects.select_related("student", "company")
        if year:
            placements = placements.filter(student__passout_year=year)
        if dept:
            placements = placements.filter(student__department=dept)
        headers = ["Roll No", "Name", "Department", "Company", "Job Role", "Package (LPA)", "Date"]
        rows = [
            [p.student.roll_no, p.student.name, p.student.department, p.company.company_name, p.job_role, p.package, p.placement_date]
            for p in placements
        ]
    elif report_type == "unplaced":
        placed_ids = Placement.objects.values_list("student_id", flat=True)
        unplaced = students.exclude(id__in=placed_ids)
        headers = ["Roll No", "Name", "Department", "Year", "Category", "Email", "Phone"]
        rows = [
            [s.roll_no, s.name, s.department, s.passout_year, s.category, s.email or "", s.phone or ""]
            for s in unplaced
        ]
    elif report_type == "company_placement":
        data = analytics.company_analytics()
        headers = ["Company", "Job Role", "Package (LPA)", "Applicants", "Selected", "Selection %"]
        rows = [
            [r["company"], r["job_role"], r["package"], r["applicants"], r["selected"], r["selection_pct"]]
            for r in data["rows"]
        ]
    elif report_type == "department_placement":
        d = analytics.department_placement()

        selected_department = request.GET.get("department")

        headers = ["Department", "Total Students", "Placed", "Placement %"]
        rows = []

        for i, label in enumerate(d["labels"]):

            # Filter department
            if selected_department and label != selected_department:
                continue

            total = d["total"][i]
            placed = d["placed"][i]

            percentage = round((placed / total) * 100, 2) if total else 0

            rows.append([label, total, placed, percentage])
    elif report_type == "salary":
        placements = Placement.objects.select_related("student", "company").order_by("-package")
        headers = ["Roll No", "Name", "Company", "Package (LPA)", "Date"]
        rows = [
            [p.student.roll_no, p.student.name, p.company.company_name, p.package, p.placement_date]
            for p in placements
        ]
    elif report_type == "interview_round":
        d = analytics.round_conversion()
        headers = ["Round", "Participants", "Cleared", "Eliminated", "Conversion %"]
        rows = [
            [r["round"], r["participants"], r["cleared"], r["eliminated"], r["conversion"]]
            for r in d["rows"]
        ]
    elif report_type == "application":
        apps = StudentApplication.objects.select_related("student", "company")
        if year:
            apps = apps.filter(student__passout_year=year)
        if dept:
            apps = apps.filter(student__department=dept)
        headers = ["Roll No", "Name", "Company", "Applied Date", "Current Round", "Status"]
        rows = [
            [a.student.roll_no, a.student.name, a.company.company_name, a.applied_date, a.current_round or "-", a.status]
            for a in apps
        ]
    elif report_type == "category_placement":
        d = analytics.category_placement()

        selected_category = request.GET.get("category")

        headers = ["Category", "Total Students", "Placed", "Placement %"]
        rows = []

        for i, label in enumerate(d["labels"]):

            # Filter by category
            if selected_category and label != selected_category:
                continue

            total = d["total"][i]
            placed = d["placed"][i]

            percentage = round((placed / total) * 100, 2) if total else 0

            rows.append([label, total, placed, percentage])
    elif report_type == "intellect_placement":
        d = analytics.intellect_placement()

        selected_intellect = request.GET.get("intellect")

        headers = ["Intellect", "Total Students", "Placed", "Placement %"]
        rows = []

        for i, label in enumerate(d["labels"]):

            # Filter by Intellect
            if selected_intellect and label != selected_intellect:
                continue

            total = d["total"][i]
            placed = d["placed"][i]

            percentage = round((placed / total) * 100, 2) if total else 0

            rows.append([label, total, placed, percentage])
    else:
        headers, rows = [], []
    return headers, rows


@login_required
def reports_page(request):
    return render(
        request,
        "reports/reports.html",
        {
            "reports": REPORT_DEFS,
            "departments": Student.objects.values_list("department", flat=True).distinct(),
            "years": Student.objects.values_list("passout_year", flat=True)
            .distinct()
            .order_by("-passout_year"),
        },
    )


@login_required
def report_preview(request, report_type):
    if report_type not in REPORT_DEFS:
        messages.error(request, "Unknown report.")
        return redirect("reports_page")
    headers, rows = _build_report(report_type, request)
    return render(
        request,
        "reports/preview.html",
        {
            "title": REPORT_DEFS[report_type],
            "report_type": report_type,
            "headers": headers,
            "rows": rows,
            "querystring": request.GET.urlencode(),
            "departments": Student.objects.values_list("department", flat=True).distinct(),
            "years": Student.objects.values_list("passout_year", flat=True)
            .distinct()
            .order_by("-passout_year"),
            "cur": {
                "department": request.GET.get("department", ""),
                "passout_year": request.GET.get("passout_year", ""),
                "search": request.GET.get("search", ""),
            },
        },
    )


@login_required
def report_export(request, report_type):
    if report_type not in REPORT_DEFS:
        messages.error(request, "Unknown report.")
        return redirect("reports_page")
    headers, rows = _build_report(report_type, request)
    fmt = request.GET.get("format", "xlsx")
    dataset = tablib.Dataset(headers=headers)
    for r in rows:
        dataset.append([str(c) for c in r])
    return _dataset_response(dataset, report_type, fmt)


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@login_required
def settings_page(request):
    return render(
        request,
        "settings/settings.html",
        {
            "category_choices": Student.CATEGORY_CHOICES,
            "company_status_choices": Company.STATUS_CHOICES,
            "application_status_choices": StudentApplication.STATUS_CHOICES,
            "round_status_choices": StudentRound.STATUS_CHOICES,
            "db_counts": {
                "students": Student.objects.count(),
                "companies": Company.objects.count(),
                "applications": StudentApplication.objects.count(),
                "placements": Placement.objects.count(),
            },
        },
    )
