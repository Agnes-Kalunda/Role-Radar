
from django.test import SimpleTestCase

from apps.opportunities.services.job_matching import (
    find_skills,
    candidate_skill_set,
    classify_role,
    calculate_experience_score,
    classify_job_location,
    match_one_job,
    match_jobs_locally,
)


class SkillDetectionTests(SimpleTestCase):

    def test_detects_canonical_skills(self):
        skills = find_skills(
            "Python, Django, PostgreSQL and Docker"
        )

        self.assertSetEqual(
            skills,
            {"Python", "Django", "PostgreSQL", "Docker"},
        )

    def test_detects_skill_aliases(self):
        skills = find_skills(
            "ReactJS, VueJS, DRF and NodeJS"
        )

        self.assertSetEqual(
            skills,
            {
                "React",
                "Vue.js",
                "Django REST Framework",
                "Node.js",
            },
        )

    def test_skill_detection_is_case_insensitive(self):
        skills = find_skills("PYTHON and django")

        self.assertSetEqual(skills, {"Python", "Django"})

    def test_does_not_match_partial_words(self):
        skills = find_skills("I enjoy reactions and scripting.")

        self.assertNotIn("React", skills)
        self.assertNotIn("Python", skills)

    def test_candidate_skills_support_strings_and_dictionaries(self):
        candidate = {
            "skills": [
                "Python",
                {"name": "PostgreSQL"},
                {"name": "Docker"},
            ]
        }

        skills = candidate_skill_set(candidate)

        self.assertSetEqual(
            skills,
            {"Python", "PostgreSQL", "Docker"},
        )

    def test_backend_frameworks_infer_api_development(self):
        candidate = {
            "skills": ["Django", "Flask"]
        }

        skills = candidate_skill_set(candidate)

        self.assertIn("API Development", skills)


    def test_generic_api_mention_does_not_count_as_api_development(self):
        skills = find_skills("Experience working with APIs.")

        self.assertNotIn("API Development", skills)

    def test_rest_apis_are_not_double_counted_as_api_development(self):
        skills = find_skills("Experience building REST APIs.")

        self.assertIn("REST APIs", skills)
        self.assertNotIn("API Development", skills)


class RoleClassificationTests(SimpleTestCase):

    def test_software_developer_is_software_role(self):
        self.assertEqual(
            classify_role("Backend Developer"),
            ("software", 100),
        )

    def test_full_stack_engineer_is_software_role(self):
        self.assertEqual(
            classify_role("Full-Stack Engineer"),
            ("software", 100),
        )

    def test_devops_is_adjacent_role(self):
        self.assertEqual(
            classify_role("DevOps Engineer"),
            ("adjacent", 80),
        )

    def test_developer_advocate_is_support_role(self):
        self.assertEqual(
            classify_role("Developer Advocate"),
            ("support", 70),
        )

    def test_api_advocate_is_support_role(self):
        self.assertEqual(
            classify_role("API Advocate"),
            ("support", 70),
        )

    def test_data_engineer_is_data_ai_role(self):
        self.assertEqual(
            classify_role("Data Engineer"),
            ("data_ai", 70),
        )

    def test_unrelated_role_is_not_technical(self):
        self.assertEqual(
            classify_role("Customer Success Manager"),
            ("unrelated", 0),
        )


class ExperienceScoringTests(SimpleTestCase):

    def test_scores_candidate_against_required_experience(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {
                "title": "Backend Developer",
                "description": "Requires at least 3 years of experience",
            },
        )

        self.assertEqual(score, 67)

    def test_zero_required_years_returns_full_score(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {
                "title": "Developer",
                "description": "0 years of experience required",
            },
        )

        self.assertEqual(score, 100)

    def test_junior_role_returns_full_score_without_requirement(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {"title": "Junior Developer"},
        )

        self.assertEqual(score, 100)

    def test_senior_role_penalizes_less_experienced_candidate(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {"title": "Senior Software Engineer"},
        )

        self.assertEqual(score, 40)

    def test_default_experience_score(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {"title": "Backend Developer"},
        )

        self.assertEqual(score, 70)


class JobLocationTests(SimpleTestCase):

    def test_kenya_based_job(self):
        result = classify_job_location({
            "location": "Nairobi, Kenya",
            "remote_type": "onsite",
        })

        self.assertEqual(
            result["location_category"],
            "kenya_based",
        )
        self.assertEqual(
            result["location_accessibility_score"],
            100,
        )

    def test_remote_job_explicitly_open_to_africa(self):
        result = classify_job_location({
            "location": "",
            "remote_type": "remote",
            "description": "We hire candidates across Africa.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_kenya_africa",
        )

    def test_worldwide_remote_job(self):
        result = classify_job_location({
            "location": "",
            "remote_type": "remote",
            "description": "Work from anywhere in the world.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )

    def test_remote_job_with_unclear_eligibility(self):
        result = classify_job_location({
            "location": "",
            "remote_type": "remote",
            "description": "We are hiring a software engineer.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )

    def test_remote_job_restricted_to_us(self):
        result = classify_job_location({
            "location": "US only",
            "remote_type": "remote",
            "description": "Applicants must be based in the US.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

    def test_explicit_kenya_exclusion(self):
        result = classify_job_location({
            "location": "",
            "remote_type": "remote",
            "description": "We cannot hire in Kenya.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

    def test_onsite_international_job_requires_relocation(self):
        result = classify_job_location({
            "location": "Berlin, Germany",
            "remote_type": "onsite",
        })

        self.assertEqual(
            result["location_category"],
            "international_relocation",
        )


    def test_africa_eligibility_overrides_company_location_in_europe(self):
        result = classify_job_location({
            "location": "Berlin, Germany",
            "remote_type": "remote",
            "description": (
                "Our headquarters are in Europe, "
                "but we hire candidates across Africa."
            ),
        })

        self.assertEqual(
            result["location_category"],
            "remote_kenya_africa",
        )

    def test_worldwide_remote_overrides_company_headquarters_location(self):
        result = classify_job_location({
            "location": "Berlin, Germany",
            "remote_type": "remote",
            "description": "This position is fully remote and open worldwide.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )

    def test_company_headquarters_alone_does_not_restrict_remote_job(self):
        result = classify_job_location({
            "location": "Berlin, Germany",
            "remote_type": "remote",
            "description": "Our company headquarters are in Berlin, Germany.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )

    def test_remote_job_restricted_to_eu(self):
        result = classify_job_location({
            "location": "Remote — EU only",
            "remote_type": "remote",
            "description": "This role is open to EU-based applicants only.",
        })

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

class JobMatchingTests(SimpleTestCase):

    def setUp(self):
        self.candidate = {
            "years_of_experience": 2,
            "skills": [
                "Python",
                "Django",
                "PostgreSQL",
                "Docker",
            ],
        }

    def test_strong_technical_match(self):
        job = {
            "title": "Backend Developer",
            "description": (
                "Build APIs using Python, Django, "
                "PostgreSQL and Docker. "
                "Requires 2 years of experience. "
                "Work from anywhere in the world."
            ),
            "requirements": "",
            "location": "",
            "remote_type": "remote",
        }

        result = match_one_job(self.candidate, job)

        self.assertEqual(result["recommendation"], "strong_match")
        self.assertEqual(result["match_score"], 100)
        self.assertEqual(result["location_category"], "remote_worldwide")
        self.assertEqual(result["score_breakdown"]["skills"], 100)

    def test_unrelated_role_cannot_become_strong_match(self):
        job = {
            "title": "Customer Success Manager",
            "description": "Experience with Python and Django.",
            "requirements": "",
            "location": "Nairobi, Kenya",
            "remote_type": "onsite",
        }

        result = match_one_job(self.candidate, job)

        self.assertLessEqual(result["match_score"], 39)
        self.assertEqual(result["recommendation"], "weak_match")

    def test_matching_returns_strengths_and_gaps(self):
        job = {
            "title": "Backend Developer",
            "description": "Python, Django, Kubernetes and Redis.",
            "requirements": "",
            "location": "Kenya",
            "remote_type": "remote",
        }

        result = match_one_job(self.candidate, job)

        self.assertIn("Python", result["strengths"])
        self.assertIn("Kubernetes", result["gaps"])
        self.assertIn("Redis", result["gaps"])

    def test_match_jobs_are_sorted_by_overall_priority(self):
        jobs = [
            {
                "title": "Backend Developer",
                "description": "Python Django PostgreSQL Docker.",
                "requirements": "",
                "location": "",
                "remote_type": "remote",
            },
            {
                "title": "Backend Developer",
                "description": (
                    "Python Django PostgreSQL Docker. "
                    "Work from anywhere in the world."
                ),
                "requirements": "",
                "location": "",
                "remote_type": "remote",
            },
        ]

        results = match_jobs_locally(self.candidate, jobs)

        self.assertEqual(len(results), 2)
        self.assertGreaterEqual(
            results[0]["overall_priority_score"],
            results[1]["overall_priority_score"],
        )
