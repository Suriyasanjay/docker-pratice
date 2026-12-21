from import_export import fields, resources
from import_export.widgets import BooleanWidget, DateWidget

from .models import Placement, Student


class StudentResource(resources.ModelResource):
    roll_no = fields.Field(attribute="roll_no", column_name="Roll No")
    name = fields.Field(attribute="name", column_name="Name")
    department = fields.Field(attribute="department", column_name="Department")
    specialization = fields.Field(
        attribute="specialization", column_name="Specialization"
    )
    passout_year = fields.Field(attribute="passout_year", column_name="Passout Year")
    gender = fields.Field(attribute="gender", column_name="Gender")
    category = fields.Field(attribute="category", column_name="Category")
    intellect = fields.Field(attribute="intellect", column_name="Intellect")
    email = fields.Field(attribute="email", column_name="Email")
    phone = fields.Field(attribute="phone", column_name="Phone")
    od_start_date = fields.Field(
        attribute="od_start_date",
        column_name="OD Date",
        widget=DateWidget(format="%Y-%m-%d"),
    )
    original_marksheet_received = fields.Field(
        attribute="original_marksheet_received",
        column_name="Original Marksheet Received",
        widget=BooleanWidget(),
    )

    class Meta:
        model = Student
        import_id_fields = ("roll_no",)
        skip_unchanged = True
        report_skipped = True
        fields = (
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
        )
        export_order = fields


class PlacementResource(resources.ModelResource):
    roll_no = fields.Field(attribute="student__roll_no", column_name="Roll No")
    student_name = fields.Field(attribute="student__name", column_name="Student Name")
    department = fields.Field(
        attribute="student__department", column_name="Department"
    )
    company = fields.Field(
        attribute="company__company_name", column_name="Company"
    )

    class Meta:
        model = Placement
        fields = (
            "roll_no",
            "student_name",
            "department",
            "company",
            "job_role",
            "package",
            "placement_date",
        )
        export_order = fields
