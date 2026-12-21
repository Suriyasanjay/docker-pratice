from django.db import models
from django.db.models import Max
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Student(TimeStampedModel):
    CATEGORY_CHOICES = [
        ("Outstanding", "Outstanding"),
        ("Satisfactory", "Satisfactory"),
        ("Average", "Average"),
        ("X", "X"),
    ]
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]
    INTELLECT_CHOICES = [
        ("C27 IS", "C27 IS"),
        ("C28 IE", "C28 IE"),
        ("C28 IS", "C28 IS"),
        # Add your remaining choices here
    ]

    roll_no = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    department = models.CharField(max_length=100, db_index=True)
    specialization = models.CharField(max_length=100, blank=True)
    passout_year = models.PositiveIntegerField(db_index=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True,null=True)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="Satisfactory", db_index=True
    )
    intellect = models.CharField(
        max_length=20,
        choices=INTELLECT_CHOICES,
        blank=True,
        null=True,
        db_index=True
    )
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    od_start_date = models.DateField(blank=True, null=True)
    original_marksheet_received = models.BooleanField(default=False)

    class Meta:
        ordering = ["roll_no"]
        indexes = [models.Index(fields=["department", "passout_year"])]

    def __str__(self):
        return f"{self.roll_no} - {self.name}"

    @property
    def placement(self):
        return Placement.objects.filter(student=self).first()

    @property
    def placement_status(self):
        if Placement.objects.filter(student=self).exists():
            return "Placed"
        if StudentApplication.objects.filter(
            student=self, status__in=["Applied", "In Progress"]
        ).exists():
            return "In Progress"
        return "Not Placed"


class Company(TimeStampedModel):
    STATUS_CHOICES = [
        ("Upcoming", "Upcoming"),
        ("Ongoing", "Ongoing"),
        ("Completed", "Completed"),
    ]

    company_name = models.CharField(max_length=150, db_index=True)
    job_role = models.CharField(max_length=150)
    package = models.DecimalField(max_digits=8, decimal_places=2, help_text="LPA")
    drive_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Upcoming")
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-drive_date", "company_name"]
        verbose_name_plural = "Companies"

    def __str__(self):
        return f"{self.company_name} ({self.job_role})"

    @property
    def applicant_count(self):
        return self.applications.count()

    @property
    def selected_count(self):
        return self.applications.filter(status="Selected").count()


class InterviewRound(models.Model):
    company = models.ForeignKey(
        Company, related_name="rounds", on_delete=models.CASCADE
    )
    round_number = models.PositiveIntegerField()
    round_name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "round_number"],
                name="unique_company_round_number",
            )
        ]

    def __str__(self):
        return f"{self.company.company_name} - R{self.round_number}: {self.round_name}"


class StudentApplication(TimeStampedModel):
    STATUS_CHOICES = [
        ("Applied", "Applied"),
        ("In Progress", "In Progress"),
        ("Selected", "Selected"),
        ("Rejected", "Rejected"),
        ("Withdrawn", "Withdrawn"),
    ]

    student = models.ForeignKey(
        Student, related_name="applications", on_delete=models.CASCADE
    )
    company = models.ForeignKey(
        Company, related_name="applications", on_delete=models.CASCADE
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Applied")
    applied_date = models.DateField(default=timezone.now)
    current_round = models.PositiveIntegerField(blank=True, null=True)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-applied_date"]
        unique_together = ("student", "company")
        indexes = [models.Index(fields=["status"])]

    def __str__(self):
        return f"{self.student.roll_no} → {self.company.company_name} [{self.status}]"

    def current_round_obj(self):
        if self.current_round:
            return self.company.rounds.filter(round_number=self.current_round).first()
        return None


class StudentRound(TimeStampedModel):
    STATUS_CHOICES = [
        ("Not Attended", "Not Attended"),
        ("Attended", "Attended"),
        ("Cleared", "Cleared"),
        ("Eliminated", "Eliminated"),
    ]

    application = models.ForeignKey(
        StudentApplication, related_name="student_rounds", on_delete=models.CASCADE
    )
    interview_round = models.ForeignKey(
        InterviewRound, related_name="student_rounds", on_delete=models.CASCADE
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="Not Attended"
    )
    performance = models.CharField(max_length=100, blank=True)
    remarks = models.TextField(blank=True)
    attended_date = models.DateField(blank=True, null=True)

    class Meta:
        ordering = ["application", "interview_round__round_number"]
        unique_together = ("application", "interview_round")

    def __str__(self):
        return f"{self.application.student.roll_no} - {self.interview_round.round_name}: {self.status}"


class Placement(TimeStampedModel):
    student = models.OneToOneField(
        Student, related_name="placement_record", on_delete=models.CASCADE
    )
    company = models.ForeignKey(
        Company, related_name="placements", on_delete=models.CASCADE
    )
    job_role = models.CharField(max_length=150)
    package = models.DecimalField(max_digits=8, decimal_places=2, help_text="LPA")
    placement_date = models.DateField(default=timezone.now)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-placement_date"]

    def __str__(self):
        return f"{self.student.roll_no} placed at {self.company.company_name}"


def sync_application_from_rounds(application):
    """Derive application status / current_round / placement from round history."""
    company = application.company
    rounds = list(
        application.student_rounds.select_related("interview_round").order_by(
            "interview_round__round_number"
        )
    )
    max_round_number = company.rounds.aggregate(m=Max("round_number"))["m"] or 0

    eliminated = next((r for r in rounds if r.status == "Eliminated"), None)
    if eliminated:
        application.status = "Rejected"
        application.current_round = eliminated.interview_round.round_number
        Placement.objects.filter(student=application.student, company=company).delete()
        application.save()
        return

    cleared = [r.interview_round.round_number for r in rounds if r.status == "Cleared"]
    if cleared:
        highest = max(cleared)
        if max_round_number and highest >= max_round_number:
            application.status = "Selected"
            application.current_round = max_round_number
            Placement.objects.update_or_create(
                student=application.student,
                defaults={
                    "company": company,
                    "job_role": company.job_role,
                    "package": company.package,
                    "placement_date": timezone.now().date(),
                },
            )
        else:
            application.status = "In Progress"
            application.current_round = highest + 1
            Placement.objects.filter(
                student=application.student, company=company
            ).delete()
    else:
        attended = [
            r.interview_round.round_number for r in rounds if r.status == "Attended"
        ]
        if attended:
            application.status = "In Progress"
            application.current_round = min(attended)
        elif application.status not in ("Withdrawn",):
            application.status = "Applied"
            application.current_round = 1 if max_round_number else None
        Placement.objects.filter(student=application.student, company=company).delete()
    application.save()
