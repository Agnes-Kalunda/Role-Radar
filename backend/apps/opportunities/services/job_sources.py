import hashlib
import html
from datetime import datetime, timezone as dt_timezone

import requests

from django.db import transaction
from django.utils.dateparse import parse_datetime
from django.utils.html import strip_tags

from apps.opportunities.models import Company, Opportunity, OpportunitySkill
from apps.profiles.models import Skill


SOURCES = {
    "remoteok": "https://remoteok.com/api",
    "arbeitnow": "https://www.arbeitnow.com/api/job-board-api?page=1",
}

HEADERS = {
    "User-Agent": "RoleRadar/1.0 (job discovery application)"
}


def fetch_json(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def clean_description(value):
    if not value:
        return ""

    return html.unescape(strip_tags(str(value))).strip()


def parse_posted_date(value):
    if not value:
        return None

    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(
            value,
            tz=dt_timezone.utc,
        )

    if isinstance(value, str):
        parsed = parse_datetime(value)

        if parsed:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt_timezone.utc)

            return parsed

    return None


def normalize_employment_type(values):
    if isinstance(values, str):
        values = [values]

    values = [str(value).lower().replace("-", "_") for value in (values or [])]

    for value in values:
        if "intern" in value:
            return "internship"
        if "part" in value:
            return "part_time"
        if "contract" in value:
            return "contract"
        if "freelance" in value:
            return "freelance"

    return "full_time"


def normalize_skills(values):
    if not isinstance(values, list):
        return []

    return list(dict.fromkeys(
        str(value).strip()[:100]
        for value in values
        if value and str(value).strip()
    ))


def normalize_remoteok():
    payload = fetch_json(SOURCES["remoteok"])

    if not isinstance(payload, list):
        raise ValueError("Unexpected Remote OK response format.")

    # Remote OK's first array item is a legal/source notice, not a job.
    jobs = []

    for item in payload:
        if not isinstance(item, dict) or not item.get("position"):
            continue

        url = item.get("url")

        if not url:
            continue

        jobs.append({
            "source": "remoteok",
            "external_id": str(item.get("id") or url),
            "title": item.get("position", "").strip(),
            "company": item.get("company") or "Unknown company",
            "description": clean_description(item.get("description")),
            "requirements": ", ".join(normalize_skills(item.get("tags"))),
            "location": item.get("location") or "Remote",
            "employment_type": normalize_employment_type(
                item.get("tags")
            ),
            "remote_type": "remote",
            "salary_min": item.get("salary_min") or None,
            "salary_max": item.get("salary_max") or None,
            "salary_currency": item.get("salary_currency") or "USD",
            "source_url": url,
            "application_url": item.get("apply_url") or url,
            "posted_at": parse_posted_date(item.get("date")),
            "skills": normalize_skills(item.get("tags")),
        })

    return jobs


def normalize_arbeitnow():
    payload = fetch_json(SOURCES["arbeitnow"])

    if not isinstance(payload, dict):
        raise ValueError("Unexpected Arbeitnow response format.")

    jobs = []

    for item in payload.get("data", []):
        if not isinstance(item, dict):
            continue

        url = item.get("url")

        if not url:
            continue

        is_remote = bool(item.get("remote"))

        jobs.append({
            "source": "arbeitnow",
            "external_id": str(item.get("slug") or url),
            "title": (item.get("title") or "").strip(),
            "company": item.get("company_name") or "Unknown company",
            "description": clean_description(item.get("description")),
            "requirements": ", ".join(normalize_skills(item.get("tags"))),
            "location": item.get("location") or "",
            "employment_type": normalize_employment_type(
                item.get("job_types")
            ),
            "remote_type": "remote" if is_remote else "unknown",
            "salary_min": None,
            "salary_max": None,
            "salary_currency": "USD",
            "source_url": url,
            "application_url": url,
            "posted_at": parse_posted_date(item.get("created_at")),
            "skills": normalize_skills(item.get("tags")),
        })

    return jobs


def save_job(job_data):
    company_name = job_data["company"].strip() or "Unknown company"

    source_url = job_data["source_url"]

    # A URL-derived ID provides a stable fallback for deduplication.
    external_id = job_data.get("external_id") or hashlib.sha256(
        source_url.encode()
    ).hexdigest()

    with transaction.atomic():

        company, _ = Company.objects.get_or_create(
            name=company_name,
            defaults={
                "location": job_data.get("location", ""),
            },
        )

        opportunity, created = Opportunity.objects.update_or_create(
            source=job_data["source"],
            external_id=external_id,
            defaults={
                "company": company,
                "title": job_data["title"],
                "description": (
                    job_data.get("description")
                    or job_data["title"]
                ),
                "requirements": job_data.get("requirements", ""),
                "location": job_data.get("location", ""),
                "employment_type": job_data["employment_type"],
                "remote_type": job_data["remote_type"],
                "salary_min": job_data.get("salary_min"),
                "salary_max": job_data.get("salary_max"),
                "salary_currency": job_data.get("salary_currency", "USD"),
                "source_url": source_url,
                "application_url": job_data.get("application_url", ""),
                "posted_at": job_data.get("posted_at"),
                "status": "active",
            },
        )

        for skill_name in job_data.get("skills", []):
            skill, _ = Skill.objects.get_or_create(
                name=skill_name,
                defaults={"category": "technical"},
            )

            OpportunitySkill.objects.get_or_create(
                opportunity=opportunity,
                skill=skill,
                defaults={"is_required": False},
            )

    return created


def sync_source(source_name):
    if source_name == "remoteok":
        jobs = normalize_remoteok()
    elif source_name == "arbeitnow":
        jobs = normalize_arbeitnow()
    else:
        raise ValueError(f"Unsupported job source: {source_name}")

    created_count = 0
    updated_count = 0
    skipped_count = 0

    for job in jobs:
        if not job.get("title"):
            skipped_count += 1
            continue

        try:
            created = save_job(job)

            if created:
                created_count += 1
            else:
                updated_count += 1

        except Exception:
            # Keep one malformed listing from stopping the whole feed.
            skipped_count += 1

    return {
        "source": source_name,
        "received": len(jobs),
        "created": created_count,
        "updated": updated_count,
        "skipped": skipped_count,
    }
