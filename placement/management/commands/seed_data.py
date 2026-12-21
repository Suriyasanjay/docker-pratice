import random
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from placement.models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
    sync_application_from_rounds,
)

DEPARTMENTS = [
    ("Computer Science", ["AI/ML", "Data Science", "Cyber Security"]),
    ("Information Technology", ["Cloud Computing", "Full Stack"]),
    ("Electronics", ["VLSI", "Embedded Systems"]),
    ("Mechanical", ["Robotics", "Design"]),
    ("Civil", ["Structures", "Transportation"]),
]
FIRST = ["Aarav", "Vivaan", "Aditya", "Diya", "Ananya", "Ishaan", "Kavya", "Rohan",
         "Meera", "Arjun", "Sara", "Karthik", "Priya", "Nikhil", "Sneha", "Rahul",
         "Pooja", "Varun", "Divya", "Aman", "Riya", "Sahil", "Neha", "Tarun"]
LAST = ["Sharma", "Verma", "Reddy", "Nair", "Iyer", "Gupta", "Patel", "Singh",
        "Rao", "Das", "Menon", "Kapoor", "Bose", "Kulkarni"]
CATEGORIES = ["Outstanding", "Satisfactory", "Average", "X"]
INTELLECTS = ["High", "Medium", "Above Average", "Average"]
GENDERS = ["Male", "Female"]

COMPANIES = [
    ("Infosys", "Software Engineer", "6.50"),
    ("TCS Digital", "Systems Engineer", "7.00"),
    ("Wipro", "Project Engineer", "5.50"),
    ("Amazon", "SDE-1", "25.00"),
    ("Microsoft", "Software Engineer", "22.00"),
    ("Deloitte", "Analyst", "9.50"),
    ("Cognizant", "Programmer Analyst", "6.00"),
    ("Zoho", "Member Technical Staff", "8.00"),
    ("Accenture", "Associate Engineer", "6.50"),
    ("Cisco", "Network Engineer", "18.00"),
]
ROUND_SETS = [
    ["Online Assessment", "Technical Interview", "HR"],
    ["Aptitude", "Technical", "Managerial", "HR"],
    ["Online Assessment", "Technical 1", "Technical 2", "Managerial", "HR"],
    ["Coding Round", "Technical Interview", "HR"],
]


class Command(BaseCommand):
    help = "Seed the database with a superuser and realistic sample placement data."

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=60)

    @transaction.atomic
    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@college.edu", "admin123")
            self.stdout.write(self.style.SUCCESS("Created superuser admin / admin123"))
        else:
            self.stdout.write("Superuser 'admin' already exists.")

        if Student.objects.exists():
            self.stdout.write(
                self.style.WARNING("Data already present — skipping sample data.")
            )
            return

        random.seed(42)
        n = options["students"]
        students = []
        for i in range(1, n + 1):
            dept, specs = random.choice(DEPARTMENTS)
            students.append(
                Student.objects.create(
                    roll_no=f"21{dept[:2].upper()}{i:03d}",
                    name=f"{random.choice(FIRST)} {random.choice(LAST)}",
                    department=dept,
                    specialization=random.choice(specs),
                    passout_year=random.choice([2024, 2025, 2026]),
                    gender=random.choice(GENDERS),
                    category=random.choices(CATEGORIES, weights=[2, 4, 3, 1])[0],
                    intellect=random.choice(INTELLECTS),
                    email=f"student{i}@college.edu",
                    phone=f"9{random.randint(100000000, 999999999)}",
                    original_marksheet_received=random.choice([True, False]),
                )
            )

        companies = []
        for idx, (name, role, pkg) in enumerate(COMPANIES):
            drive = date.today() - timedelta(days=random.randint(5, 300))
            c = Company.objects.create(
                company_name=name,
                job_role=role,
                package=Decimal(pkg),
                drive_date=drive,
                status=random.choice(["Completed", "Completed", "Ongoing", "Upcoming"]),
                remarks="Campus drive",
            )
            rounds = random.choice(ROUND_SETS)
            for rn, rname in enumerate(rounds, start=1):
                InterviewRound.objects.create(
                    company=c, round_number=rn, round_name=rname
                )
            companies.append(c)

        placed_students = set()
        for c in companies:
            rounds = list(c.rounds.order_by("round_number"))
            if not rounds:
                continue
            applicants = random.sample(students, random.randint(12, min(30, len(students))))
            for st in applicants:
                app = StudentApplication.objects.create(
                    student=st,
                    company=c,
                    status="Applied",
                    applied_date=c.drive_date or timezone.now().date(),
                )
                if c.status == "Upcoming":
                    continue
                # simulate progress round by round
                survived = True
                for r in rounds:
                    if not survived:
                        StudentRound.objects.create(
                            application=app, interview_round=r, status="Not Attended"
                        )
                        continue
                    # 60% clear each round; last round tighter
                    roll = random.random()
                    if roll < 0.60:
                        status = "Cleared"
                    else:
                        status = "Eliminated"
                        survived = False
                    StudentRound.objects.create(
                        application=app,
                        interview_round=r,
                        status=status,
                        performance=random.choice(["Good", "Average", "Excellent", ""]),
                        attended_date=c.drive_date,
                    )
                # prevent double placement in seed by resetting last cleared if already placed
                sync_application_from_rounds(app)
                app.refresh_from_db()
                if app.status == "Selected":
                    if st.id in placed_students:
                        # already placed elsewhere; roll back this placement to rejected
                        last = app.student_rounds.order_by(
                            "-interview_round__round_number"
                        ).first()
                        last.status = "Eliminated"
                        last.save()
                        sync_application_from_rounds(app)
                    else:
                        placed_students.add(st.id)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {Student.objects.count()} students, "
                f"{Company.objects.count()} companies, "
                f"{StudentApplication.objects.count()} applications, "
                f"{Placement.objects.count()} placements."
            )
        )
