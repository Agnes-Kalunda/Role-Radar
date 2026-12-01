import logging

from django.shortcuts import get_object_or_404
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.profiles.models import CandidateProfile
from .models import JobApplication, ApplicationPreparation

from ai.agents.application_intelligence import prepare_application

logger = logging.getLogger(__name__)


class ApplicationPreparationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application = get_object_or_404(
            JobApplication.objects.select_related(
                "profile__user",
                "opportunity__company",
            ),
            pk=application_id,
            profile__user=request.user,
        )

        try:
            preparation = application.preparation
        except ObjectDoesNotExist:
            return Response(
                {"message": "This application has not been prepared yet."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(self.serialize(preparation))

    def post(self, request, application_id):
        application = get_object_or_404(
            JobApplication.objects.select_related(
                "profile__user",
                "opportunity__company",
            ),
            pk=application_id,
            profile__user=request.user,
        )

        profile = get_object_or_404(
            CandidateProfile,
            pk=application.profile_id,
            user=request.user,
        )

        tone = request.data.get("tone", "professional")
        allowed_tones = ["professional", "confident", "conversational"]

        if tone not in allowed_tones:
            return Response(
                {"error": "Choose professional, confident or conversational tone."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        candidate = {
            "name": request.user.get_full_name(),
            "email": request.user.email,
            "headline": profile.headline,
            "summary": profile.summary,
            "location": profile.location,
            "years_of_experience": profile.years_of_experience,
            "skills": [
                {
                    "name": item.skill.name,
                    "proficiency": item.proficiency,
                    "years_of_experience": item.years_of_experience,
                }
                for item in profile.skills.select_related("skill").all()
            ],
            "work_experience": [
                {
                    "job_title": item.job_title,
                    "company": item.company,
                    "description": item.description,
                    "start_date": item.start_date,
                    "end_date": item.end_date,
                    "is_current": item.is_current,
                }
                for item in profile.work_experiences.all()
            ],
            "education": [
                {
                    "institution": item.institution,
                    "qualification": item.qualification,
                    "field_of_study": item.field_of_study,
                    "description": item.description,
                }
                for item in profile.education.all()
            ],
        }

        job = application.opportunity

        opportunity = {
            "title": job.title,
            "company": job.company.name,
            "description": job.description,
            "requirements": job.requirements,
            "location": job.location,
            "employment_type": job.employment_type,
            "remote_type": job.remote_type,
            "required_skills": [
                item.skill.name
                for item in job.skill_requirements.select_related("skill").all()
            ],
            "source_url": job.source_url,
        }

        company_research = {}

        try:
            research = job.company.research
            company_research = {
                "summary": research.summary,
                "products_services": research.products_services,
                "engineering_relevance": research.engineering_relevance,
                "technology_signals": research.technology_signals,
                "evidence_notes": research.evidence_notes,
                "sources": research.sources,
            }
        except ObjectDoesNotExist:
            pass

        try:
            result = prepare_application(
                candidate=candidate,
                opportunity=opportunity,
                company_research=company_research,
                tone=tone,
            )

            with transaction.atomic():
                preparation, _ = ApplicationPreparation.objects.update_or_create(
                    application=application,
                    defaults={
                        "cover_letter": result["cover_letter"],
                        "fit_summary": result["fit_summary"],
                        "strengths": result["strengths"],
                        "gaps": result["gaps"],
                        "cv_suggestions": result["cv_suggestions"],
                        "interview_questions": result["interview_questions"],
                    },
                )

                application.cover_letter = result["cover_letter"]
                application.save(update_fields=["cover_letter", "updated_at"])

            return Response(
                self.serialize(preparation),
                status=status.HTTP_200_OK,
            )

        except Exception:
            logger.exception(
                "Application preparation failed for application_id=%s",
                application_id,
            )
            return Response(
                {"error": "Application preparation failed. Please try again later."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

    @staticmethod
    def serialize(preparation):
        return {
            "application_id": preparation.application_id,
            "cover_letter": preparation.cover_letter,
            "fit_summary": preparation.fit_summary,
            "strengths": preparation.strengths,
            "gaps": preparation.gaps,
            "cv_suggestions": preparation.cv_suggestions,
            "interview_questions": preparation.interview_questions,
            "updated_at": preparation.updated_at,
        }
