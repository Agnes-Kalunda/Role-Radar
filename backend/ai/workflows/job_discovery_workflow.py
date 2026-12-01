from apps.opportunities.services.job_matching import (
    match_jobs_locally,
)


def discover_matching_jobs(candidate_profile, jobs):
    return match_jobs_locally(
        candidate=candidate_profile,
        jobs=jobs,
    )
