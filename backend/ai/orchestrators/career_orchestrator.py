from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from ai.workflows.job_discovery_workflow import discover_matching_jobs
from ai.agents.company_research import (
    research_company as run_company_research,
)
from ai.agents.application_intelligence import prepare_application
from apps.opportunities.services.company_research import (
    fetch_company_website,
)


class CareerState(TypedDict, total=False):
    candidate_profile: dict
    jobs: list[dict]
    matches: list[dict]
    company_research: list[dict]
    application_preparations: list[dict]
    errors: list[str]


def match_jobs(state: CareerState) -> dict:
    candidate = state.get("candidate_profile", {})
    jobs = state.get("jobs", [])

    if not candidate:
        return {
            "matches": [],
            "errors": state.get("errors", []) + [
                "Candidate profile is missing."
            ],
        }

    if not jobs:
        return {"matches": []}

    try:
        matches = discover_matching_jobs(candidate, jobs)
        return {"matches": matches}

    except Exception as exc:
        return {
            "matches": [],
            "errors": state.get("errors", []) + [
                f"Job matching failed: {str(exc)}"
            ],
        }


def research_companies(state: CareerState) -> dict:
    matches = state.get("matches", [])

    research_results = []
    errors = list(state.get("errors", []))
    researched_companies = set()

    for match in matches:
        if match.get("match_score", 0) < 60:
            continue

        job = match.get("job", {})
        company_name = job.get("company", "").strip()
        website = job.get("company_website", "").strip()

        if not company_name or not website:
            continue

        company_key = company_name.lower()

        if company_key in researched_companies:
            continue

        if len(researched_companies) >= 5:
            break

        researched_companies.add(company_key)

        company_data = {
            "name": company_name,
            "website": website,
            "description": job.get("company_description", ""),
            "industry": job.get("company_industry", ""),
            "location": job.get("location", ""),
        }

        try:
            website_content = fetch_company_website(website)

            result = run_company_research({
                "company": company_data,
                "website_content": website_content,
                "research": {},
                "error": "",
            })

            research_results.append({
                "company": company_name,
                "match_score": match.get("match_score"),
                "research": result["research"],
                "source": website_content["url"],
            })

        except Exception as exc:
            errors.append(
                f"Company research failed for {company_name}: {str(exc)}"
            )

    return {
        "company_research": research_results,
        "errors": errors,
    }


def prepare_applications(state: CareerState) -> dict:
    candidate = state.get("candidate_profile", {})
    matches = state.get("matches", [])
    research_results = state.get("company_research", [])

    preparations = []
    errors = list(state.get("errors", []))

    research_by_company = {
        item["company"].strip().lower(): item["research"]
        for item in research_results
    }

    eligible_matches = [
        match for match in matches
        if match.get("match_score", 0) >= 80
    ][:3]

    for match in eligible_matches:
        job = match.get("job", {})
        company_name = job.get("company", "")

        opportunity = {
            "id": job.get("id"),
            "title": job.get("title"),
            "company": company_name,
            "description": job.get("description", ""),
            "requirements": job.get("requirements", ""),
            "location": job.get("location", ""),
            "employment_type": job.get("employment_type", ""),
            "remote_type": job.get("remote_type", ""),
            "required_skills": job.get("required_skills", []),
            "application_url": job.get("application_url", ""),
            "source_url": job.get("source_url", ""),
        }

        company_research = research_by_company.get(
            company_name.strip().lower(),
            {},
        )

        try:
            result = prepare_application(
                candidate=candidate,
                opportunity=opportunity,
                company_research=company_research,
                tone="professional",
            )

            preparations.append({
                "job_id": job.get("id"),
                "job_title": job.get("title"),
                "company": company_name,
                "match_score": match.get("match_score"),
                "application_url": job.get("application_url", ""),
                "draft": result,
                "review_required": True,
            })

        except Exception as exc:
            errors.append(
                f"Application preparation failed for "
                f"{company_name}: {str(exc)}"
            )

    return {
        "application_preparations": preparations,
        "errors": errors,
    }


def build_career_graph():
    graph = StateGraph(CareerState)

    graph.add_node("match_jobs", match_jobs)
    graph.add_node("research_companies", research_companies)
    graph.add_node("prepare_applications", prepare_applications)

    graph.add_edge(START, "match_jobs")
    graph.add_edge("match_jobs", "research_companies")
    graph.add_edge("research_companies", "prepare_applications")
    graph.add_edge("prepare_applications", END)

    return graph.compile()


career_graph = build_career_graph()


def run_career_workflow(candidate_profile: dict, jobs: list[dict]) -> dict:
    initial_state = {
        "candidate_profile": candidate_profile,
        "jobs": jobs,
        "matches": [],
        "company_research": [],
        "application_preparations": [],
        "errors": [],
    }

    return career_graph.invoke(initial_state)
