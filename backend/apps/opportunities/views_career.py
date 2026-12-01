import logging

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.profiles.models import CandidateProfile
from apps.opportunities.models import Opportunity
from ai.orchestrators.career_orchestrator import run_career_workflow

logger = logging.getLogger(__name__)


class CareerOrchestratorView(APIView):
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
                {"error": "Complete your candidate profile first."},
                status=status.HTTP_400_BAD_REQUEST,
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
                    "years_of_experience": float(item.years_of_experience),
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
                    "institution": item.institution,
                    "qualification": item.qualification,
                    "field_of_study": item.field_of_study,
                }
                for item in profile.education.all()
            ],
        }

        jobs_queryset = (
            Opportunity.objects.filter(status="active")
            .select_related("company")
            .prefetch_related("required_skills")[:20]
        )

        jobs = [
            {
                "id": job.id,
                "title": job.title,
                "company": job.company.name,
                "description": job.description,
                "requirements": job.requirements,
                "location": job.location,
                "employment_type": job.employment_type,
                "remote_type": job.remote_type,
                "required_skills": [
                    skill.name for skill in job.required_skills.all()
                ],
                "source": job.source,
                "source_url": job.source_url,
                "application_url": job.application_url,
                "company_website": job.company.website,
                "company_description": job.company.description,
                "company_industry": job.company.industry,
            }
            for job in jobs_queryset
        ]

        if not jobs:
            return Response({
                "jobs_evaluated": 0,
                "matches": [],
                "errors": [],
            })

        try:
            result = run_career_workflow(candidate, jobs)

            return Response({
                "jobs_evaluated": len(jobs),
                "matches": result.get("matches", []),
                "company_research": result.get("company_research", []),
                "errors": result.get("errors", []),
            })

        except Exception:
            logger.exception("Career orchestration failed")
            return Response(
                {"error": "Career workflow failed. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
