from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.dashboard, name="dashboard"),
    # Students
    path("students/", views.student_list, name="student_list"),
    path("students/create/", views.student_create, name="student_create"),
    path("students/import/", views.student_import, name="student_import"),
    path(
        "students/import-template/",
        views.student_import_template,
        name="student_import_template",
    ),
    path("students/export/", views.student_export, name="student_export"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/<int:pk>/edit/", views.student_edit, name="student_edit"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    # Companies
    path("companies/", views.company_list, name="company_list"),
    path("companies/create/", views.company_create, name="company_create"),
    path("companies/<int:pk>/", views.company_detail, name="company_detail"),
    path("companies/<int:pk>/edit/", views.company_edit, name="company_edit"),
    path("companies/<int:pk>/delete/", views.company_delete, name="company_delete"),
    # Interview rounds
    path("companies/<int:company_pk>/rounds/add/", views.round_add, name="round_add"),
    path("rounds/<int:pk>/edit/", views.round_edit, name="round_edit"),
    path("rounds/<int:pk>/delete/", views.round_delete, name="round_delete"),
    # Applications
    path("applications/", views.application_list, name="application_list"),
    path("applications/create/", views.application_create, name="application_create"),
    path("applications/<int:pk>/", views.application_detail, name="application_detail"),
    path("applications/<int:pk>/edit/", views.application_edit, name="application_edit"),
    path(
        "applications/<int:pk>/delete/",
        views.application_delete,
        name="application_delete",
    ),
    # Interview tracking
    path("interviews/", views.interview_tracking, name="interview_tracking"),
    # Placements
    path("placements/", views.placement_list, name="placement_list"),
    path("placements/create/", views.placement_create, name="placement_create"),
    path("placements/<int:pk>/edit/", views.placement_edit, name="placement_edit"),
    path("placements/<int:pk>/delete/", views.placement_delete, name="placement_delete"),
    # Analytics
    path("analytics/", views.analytics_page, name="analytics_page"),
    # Reports
    path("reports/", views.reports_page, name="reports_page"),
    path("reports/<str:report_type>/", views.report_preview, name="report_preview"),
    path(
        "reports/<str:report_type>/export/",
        views.report_export,
        name="report_export",
    ),
    # Settings
    path("settings/", views.settings_page, name="settings_page"),
]
