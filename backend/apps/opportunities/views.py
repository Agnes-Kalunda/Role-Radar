import logging

from django.db.models import Q

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Opportunity
from .serializers import OpportunitySerializer

from apps.profiles.models import CandidateProfile

logger = logging.getLogger(__name__)


class JobPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50


class JobSearchView(generics.ListAPIView):

    serializer_class = OpportunitySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = JobPagination

    def get_queryset(self):

        queryset = Opportunity.objects.filter(
            status="active"
        ).select_related(
            "company"
        ).prefetch_related(
            "skill_requirements__skill"
        )

        params = self.request.query_params

        search = params.get("q")
        location = params.get("location")
        remote_type = params.get("remote_type")
        employment_type = params.get("employment_type")
        source = params.get("source")

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(requirements__icontains=search)
                | Q(company__name__icontains=search)
            )

        if location:
            queryset = queryset.filter(
                Q(location__icontains=location)
                | Q(company__location__icontains=location)
            )

        if remote_type:
            queryset = queryset.filter(
                remote_type=remote_type
            )

        if employment_type:
            queryset = queryset.filter(
                employment_type=employment_type
            )

        if source:
            queryset = queryset.filter(
                source=source
            )

        ordering = params.get("ordering", "-discovered_at")

        allowed_ordering = {
            "posted_at",
            "-posted_at",
            "discovered_at",
            "-discovered_at",
            "title",
            "-title",
        }

        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)

        return queryset


class JobMatchingView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        try:
            profile = CandidateProfile.objects.prefetch_related(
                "skills__skill",
                "work_experiences",
                "education",
            ).get(user=request.user)

        except CandidateProfile.DoesNotExist:
            return Response(
                {
                    "error": (
                        "Complete your candidate profile "
                        "before requesting job matches."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        from ai.workflows.job_discovery_workflow import (
            discover_matching_jobs,
        )

        candidate = {
            "headline": profile.headline,
            "summary": profile.summary,
            "location": profile.location,
            "years_of_experience": profile.years_of_experience,
            "skills": [
                {
                    "name": item.skill.name,
                    "proficiency": item.proficiency,
                    "years_of_experience": float(
                        item.years_of_experience
                    ),
                }
                for item in profile.skills.all()
            ],
            "experience": [
                {
                    "job_title": item.job_title,
                    "company": item.company,
                    "description": item.description,
                }
                for item in profile.work_experiences.all()
            ],
            "education": [
                {
                    "qualification": item.qualification,
                    "field_of_study": item.field_of_study,
                }
                for item in profile.education.all()
            ],
        }

        queryset = Opportunity.objects.filter(
            status="active"
        ).select_related(
            "company"
        ).prefetch_related(
            "skill_requirements__skill"
        ).order_by("-posted_at", "-discovered_at")

        remote_type = request.data.get("remote_type")
        employment_type = request.data.get("employment_type")
        location = request.data.get("location")

        if remote_type:
            queryset = queryset.filter(
                remote_type=remote_type
            )

        if employment_type:
            queryset = queryset.filter(
                employment_type=employment_type
            )

        if location:
            queryset = queryset.filter(
                location__icontains=location
            )

        jobs = list(queryset)

        job_data = [
            {
                "id": str(job.id),
                "title": job.title,
                "company": job.company.name,
                "description": job.description,
                "requirements": job.requirements,
                "location": job.location,
                "employment_type": job.employment_type,
                "remote_type": job.remote_type,
                "required_skills": [
                    item.skill.name
                    for item in job.skill_requirements.all()
                ],
                "source": job.source,
                "source_url": job.source_url,
                "application_url": job.application_url,
            }
            for job in jobs
        ]

        try:
            matches = discover_matching_jobs(
                candidate_profile=candidate,
                jobs=job_data,
            )

        except Exception:
            logger.exception(
                "RoleRadar job matching workflow failed."
            )

            return Response(
                {
                    "error": "Job matching is temporarily unavailable."
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "candidate": request.user.username,
            "jobs_evaluated": len(job_data),
            "matches": matches,
        })