import logging

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

from .models import CandidateProfile
from .serializers import ResumeUploadSerializer

from .services.resume_parser import extract_resume_text
from .services.cv_intelligence import extract_candidate_information


logger = logging.getLogger(__name__)


class ResumeUploadView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
    ]

    def post(self, request):

        serializer = ResumeUploadSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data["resume"]

        try:
            resume_text = extract_resume_text(uploaded_file)

            extracted_information = extract_candidate_information(
                resume_text
            )

            profile, _ = CandidateProfile.objects.get_or_create(
                user=request.user
            )

            uploaded_file.seek(0)

            profile.resume.save(
                uploaded_file.name,
                uploaded_file,
                save=False,
            )

            profile.save(update_fields=["resume", "updated_at"])

            return Response(
                {
                    "message": (
                        "CV processed successfully. "
                        "Review the extracted information before saving."
                    ),
                    "profile_draft": extracted_information,
                    "review_required": True,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception:
            logger.exception(
                "CV processing failed for user %s",
                request.user.pk,
            )

            return Response(
                {
                    "error": (
                        "CV processing failed. "
                        "Please try again."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )




import logging

from django.db import transaction
from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from apps.profiles.models import (
    CandidateProfile,
    Skill,
    CandidateSkill,
    WorkExperience,
    Education,
)
from .serializers import ResumeApprovalSerializer

logger = logging.getLogger(__name__)


class ResumeApprovalView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = ResumeApprovalSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data

        profile, _ = CandidateProfile.objects.get_or_create(
            user=request.user
        )

        # Update the user's account details only with approved values.
        full_name = data.get("full_name", "").strip()
        if full_name:
            name_parts = full_name.split(maxsplit=1)
            request.user.first_name = name_parts[0]
            request.user.last_name = name_parts[1] if len(name_parts) > 1 else ""

        if "email" in data:
            request.user.email = data["email"]

        request.user.save()

        # Update the candidate profile.
        for field in [
            "phone_number",
            "headline",
            "summary",
            "location",
            "years_of_experience",
        ]:
            if field in data:
                setattr(profile, field, data[field])

        profile.save()

        # Add or update skills without duplicating them.
        for item in data.get("skills", []):
            skill, _ = Skill.objects.get_or_create(
                name=item["name"].strip(),
                defaults={"category": item.get("category", "technical")},
            )

            CandidateSkill.objects.update_or_create(
                profile=profile,
                skill=skill,
                defaults={
                    "proficiency": item.get("proficiency", "intermediate"),
                    "years_of_experience": item.get("years_of_experience", 0),
                },
            )

        # Save work history, preserving original CV date text.
        for item in data.get("work_experience", []):
            WorkExperience.objects.update_or_create(
                profile=profile,
                job_title=item["job_title"],
                company=item["company"],
                defaults={
                    "location": item.get("location", ""),
                    "description": item.get("description", ""),
                    "start_date": item.get("start_date"),
                    "end_date": item.get("end_date"),
                    "start_date_text": item.get("start_date_text", ""),
                    "end_date_text": item.get("end_date_text", ""),
                    "is_current": item.get("is_current", False),
                },
            )

        # Save education without duplicating matching entries.
        for item in data.get("education", []):
            Education.objects.update_or_create(
                profile=profile,
                institution=item["institution"],
                qualification=item["qualification"],
                field_of_study=item.get("field_of_study", ""),
                defaults={
                    "start_date": item.get("start_date"),
                    "end_date": item.get("end_date"),
                    "start_date_text": item.get("start_date_text", ""),
                    "end_date_text": item.get("end_date_text", ""),
                    "description": item.get("description", ""),
                },
            )

        return Response(
            {
                "message": "Your CV information has been approved and saved.",
                "profile_id": profile.id,
                "skills_saved": len(data.get("skills", [])),
                "work_experience_submitted": len(data.get("work_experience", [])),
                "education_submitted": len(data.get("education", [])),
            },
            status=status.HTTP_200_OK,
        )
