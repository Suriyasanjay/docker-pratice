from django import forms

from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
)


class BaseStyledForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            css = "form-control"
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css = "form-control form-select"
            widget.attrs.setdefault("class", css)
            widget.attrs.setdefault("data-testid", f"field-{name}")


class StudentForm(BaseStyledForm):
    class Meta:
        model = Student
        fields = [
            "roll_no",
            "name",
            "department",
            "specialization",
            "passout_year",
            "gender",
            "category",
            "intellect",
            "email",
            "phone",
            "od_start_date",
            "original_marksheet_received",
        ]
        widgets = {
            "od_start_date": forms.DateInput(attrs={"type": "date"}),
        }


class CompanyForm(BaseStyledForm):
    class Meta:
        model = Company
        fields = [
            "company_name",
            "job_role",
            "package",
            "drive_date",
            "status",
            "remarks",
        ]
        widgets = {
            "drive_date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }


class InterviewRoundForm(BaseStyledForm):
    class Meta:
        model = InterviewRound
        fields = ["round_number", "round_name", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}


class StudentApplicationForm(BaseStyledForm):
    class Meta:
        model = StudentApplication
        fields = [
            "student",
            "company",
            "status",
            "applied_date",
            "current_round",
            "remarks",
        ]
        widgets = {
            "applied_date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 2}),
        }


class PlacementForm(BaseStyledForm):
    class Meta:
        model = Placement
        fields = [
            "student",
            "company",
            "job_role",
            "package",
            "placement_date",
            "remarks",
        ]
        widgets = {
            "placement_date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 2}),
        }


class ImportForm(forms.Form):
    file = forms.FileField(
        label="Excel / CSV file",
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control", "accept": ".xlsx,.xls,.csv"}
        ),
    )
