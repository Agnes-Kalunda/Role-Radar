from .views_career import CareerOrchestratorView
from django.urls import path

from .views import JobSearchView, JobMatchingView
from .views_company_research import CompanyResearchView

urlpatterns = [
    path("career/run/", CareerOrchestratorView.as_view(), name="career-orchestrator"),
    path("", JobSearchView.as_view(), name="job-search"),
    path("matches/", JobMatchingView.as_view(), name="job-matches"),
    path(
        "companies/<int:company_id>/research/",
        CompanyResearchView.as_view(),
        name="company-research",
    ),
]
