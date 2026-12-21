from rest_framework import serializers

from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
)


class StudentSerializer(serializers.ModelSerializer):
    placement_status = serializers.CharField(read_only=True)

    class Meta:
        model = Student
        fields = "__all__"


class InterviewRoundSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewRound
        fields = "__all__"


class CompanySerializer(serializers.ModelSerializer):
    applicant_count = serializers.IntegerField(read_only=True)
    selected_count = serializers.IntegerField(read_only=True)
    rounds = InterviewRoundSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = "__all__"


class StudentApplicationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.name", read_only=True)
    student_roll_no = serializers.CharField(source="student.roll_no", read_only=True)
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = StudentApplication
        fields = "__all__"


class StudentRoundSerializer(serializers.ModelSerializer):
    round_name = serializers.CharField(
        source="interview_round.round_name", read_only=True
    )
    student_roll_no = serializers.CharField(
        source="application.student.roll_no", read_only=True
    )

    class Meta:
        model = StudentRound
        fields = "__all__"


class PlacementSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.name", read_only=True)
    student_roll_no = serializers.CharField(source="student.roll_no", read_only=True)
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = Placement
        fields = "__all__"
