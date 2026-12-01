from django.urls import path
from .views_company_research import CompanyResearchView

urlpatterns = [
    path(
        "companies/<int:company_id>/research/",
        CompanyResearchView.as_view(),
        name="company-research",
    ),
]
