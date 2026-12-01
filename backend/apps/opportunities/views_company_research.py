
import logging

import requests

from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from .models import Company, CompanyResearch
from .services.company_research import fetch_company_website
from ai.agents.company_research import research_company

logger = logging.getLogger(__name__)


class CompanyResearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        company = get_object_or_404(Company, pk=company_id)

        try:
            research = company.research
        except CompanyResearch.DoesNotExist:
            return Response(
                {"message": "This company has not been researched yet."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(self.serialize_research(company, research))

    def post(self, request, company_id):
        company = get_object_or_404(Company, pk=company_id)

        if not company.website:
            return Response(
                {"error": "This company does not have a website recorded."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            website_content = fetch_company_website(company.website)

            company_data = {
                "name": company.name,
                "website": company.website,
                "description": company.description,
                "industry": company.industry,
                "location": company.location,
            }

            result = research_company({
                "company": company_data,
                "website_content": website_content,
                "research": {},
                "error": "",
            })

            research_data = result["research"]

            with transaction.atomic():
                research, _ = CompanyResearch.objects.update_or_create(
                    company=company,
                    defaults={
                        "summary": research_data["summary"],
                        "products_services": research_data["products_services"],
                        "engineering_relevance": research_data["engineering_relevance"],
                        "technology_signals": research_data["technology_signals"],
                        "questions_to_ask": research_data["questions_to_ask"],
                        "evidence_notes": research_data["evidence_notes"],
                        "sources": [
                            {
                                "type": "company_website",
                                "url": website_content["url"],
                                "title": website_content["title"],
                            }
                        ],
                    },
                )

            return Response(
                self.serialize_research(company, research),
                status=status.HTTP_200_OK,
            )

        except (ValueError, requests.RequestException) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception:
            logger.exception(
                "Company research failed for company_id=%s",
                company_id,
            )
            return Response(
                {"error": "Company research failed. Please try again later."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

    @staticmethod
    def serialize_research(company, research):
        return {
            "company": {
                "id": company.id,
                "name": company.name,
                "website": company.website,
                "industry": company.industry,
                "location": company.location,
            },
            "research": {
                "summary": research.summary,
                "products_services": research.products_services,
                "engineering_relevance": research.engineering_relevance,
                "technology_signals": research.technology_signals,
                "questions_to_ask": research.questions_to_ask,
                "evidence_notes": research.evidence_notes,
                "sources": research.sources,
                "researched_at": research.researched_at,
            },
        }
