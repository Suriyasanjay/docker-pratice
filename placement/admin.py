from django.contrib import admin

from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
)


class InterviewRoundInline(admin.TabularInline):
    model = InterviewRound
    extra = 0
    ordering = ("round_number",)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "roll_no",
        "name",
        "department",
        "specialization",
        "passout_year",
        "category",
        "intellect",
    )
    list_filter = ("department", "passout_year", "category", "gender")
    search_fields = ("roll_no", "name", "email")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("company_name", "job_role", "package", "drive_date", "status")
    list_filter = ("status", "drive_date")
    search_fields = ("company_name", "job_role")
    inlines = [InterviewRoundInline]


@admin.register(InterviewRound)
class InterviewRoundAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "round_number",
        "round_name",
    )
    list_filter = ("company",)
    ordering = ("company", "round_number")


@admin.register(StudentApplication)
class StudentApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "company", "status", "applied_date", "current_round")
    list_filter = ("status", "company")
    search_fields = ("student__roll_no", "student__name", "company__company_name")


@admin.register(StudentRound)
class StudentRoundAdmin(admin.ModelAdmin):
    list_display = ("application", "interview_round", "status", "attended_date")
    list_filter = ("status",)


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ("student", "company", "job_role", "package", "placement_date")
    list_filter = ("company", "placement_date")
    search_fields = ("student__roll_no", "student__name", "company__company_name")
