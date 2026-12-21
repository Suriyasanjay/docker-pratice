from django.db.models import Count, Q
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import analytics
from .models import (
    Company,
    InterviewRound,
    Placement,
    Student,
    StudentApplication,
    StudentRound,
    sync_application_from_rounds,
)
from .serializers import (
    CompanySerializer,
    InterviewRoundSerializer,
    PlacementSerializer,
    StudentApplicationSerializer,
    StudentRoundSerializer,
    StudentSerializer,
)


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer

    def get_queryset(self):
        qs = Student.objects.all()
        p = self.request.query_params
        for f in ["department", "specialization", "category", "intellect", "passout_year"]:
            if p.get(f):
                qs = qs.filter(**{f: p.get(f)})
        if p.get("search"):
            s = p["search"]
            qs = qs.filter(
                Q(roll_no__icontains=s) | Q(name__icontains=s) | Q(email__icontains=s)
            )
        return qs


class CompanyViewSet(viewsets.ModelViewSet):
    serializer_class = CompanySerializer

    def get_queryset(self):
        qs = Company.objects.all()
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("search"):
            qs = qs.filter(company_name__icontains=p["search"])
        return qs


class InterviewRoundViewSet(viewsets.ModelViewSet):
    serializer_class = InterviewRoundSerializer

    def get_queryset(self):
        qs = InterviewRound.objects.select_related("company")
        if self.request.query_params.get("company"):
            qs = qs.filter(company_id=self.request.query_params["company"])
        return qs


class StudentApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = StudentApplicationSerializer

    def get_queryset(self):
        qs = StudentApplication.objects.select_related("student", "company")
        p = self.request.query_params
        if p.get("company"):
            qs = qs.filter(company_id=p["company"])
        if p.get("student"):
            qs = qs.filter(student_id=p["student"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        return qs


class StudentRoundViewSet(viewsets.ModelViewSet):
    serializer_class = StudentRoundSerializer

    def get_queryset(self):
        qs = StudentRound.objects.select_related(
            "application", "interview_round", "application__student"
        )
        p = self.request.query_params
        if p.get("application"):
            qs = qs.filter(application_id=p["application"])
        if p.get("interview_round"):
            qs = qs.filter(interview_round_id=p["interview_round"])
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        sync_application_from_rounds(obj.application)

    def perform_update(self, serializer):
        obj = serializer.save()
        sync_application_from_rounds(obj.application)


class PlacementViewSet(viewsets.ModelViewSet):
    serializer_class = PlacementSerializer

    def get_queryset(self):
        qs = Placement.objects.select_related("student", "company")
        p = self.request.query_params
        if p.get("company"):
            qs = qs.filter(company_id=p["company"])
        if p.get("department"):
            qs = qs.filter(student__department=p["department"])
        if p.get("passout_year"):
            qs = qs.filter(student__passout_year=p["passout_year"])
        return qs


def _params(request):
    return {k: v for k, v in request.query_params.items() if v}


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_dashboard(request):
    p = _params(request)
    return Response(
        {
            "stats": analytics.dashboard_stats(p),
            "monthly_placement": analytics.monthly_placement(p),
            "department_placement": analytics.department_placement(p),
            "company_selection": analytics.company_selection(p),
            "application_status": analytics.application_status(p),
            "category_placement": analytics.category_placement(p),
            "intellect_placement": analytics.intellect_placement(p),
            "salary_distribution": analytics.salary_distribution(p),
            "round_conversion": analytics.round_conversion(p),
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_departments(request):
    return Response(analytics.department_placement(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_companies(request):
    return Response(analytics.company_analytics(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_rounds(request):
    return Response(analytics.round_conversion(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_salary(request):
    return Response(analytics.salary_analytics(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_category(request):
    return Response(analytics.category_placement(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_intellect(request):
    return Response(analytics.intellect_placement(_params(request)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_monthly(request):
    return Response(analytics.monthly_placement(_params(request)))
