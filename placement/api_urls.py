from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register(r"students", api_views.StudentViewSet, basename="student")
router.register(r"companies", api_views.CompanyViewSet, basename="company")
router.register(
    r"interview-rounds", api_views.InterviewRoundViewSet, basename="interviewround"
)
router.register(
    r"applications", api_views.StudentApplicationViewSet, basename="application"
)
router.register(r"student-rounds", api_views.StudentRoundViewSet, basename="studentround")
router.register(r"placements", api_views.PlacementViewSet, basename="placement")

urlpatterns = [
    path("analytics/dashboard/", api_views.analytics_dashboard),
    path("analytics/departments/", api_views.analytics_departments),
    path("analytics/companies/", api_views.analytics_companies),
    path("analytics/rounds/", api_views.analytics_rounds),
    path("analytics/salary/", api_views.analytics_salary),
    path("analytics/category-placement/", api_views.analytics_category),
    path("analytics/intellect-placement/", api_views.analytics_intellect),
    path("analytics/monthly-placement/", api_views.analytics_monthly),
    path("", include(router.urls)),
]
