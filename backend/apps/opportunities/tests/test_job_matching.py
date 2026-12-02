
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

    def test_missing_candidate_skills_returns_empty_set(self):
        skills = candidate_skill_set({})

        self.assertSetEqual(skills, set())

    def test_none_candidate_skills_returns_empty_set(self):
        skills = candidate_skill_set({"skills": None})

        self.assertSetEqual(skills, set())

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

    def test_missing_experience_returns_neutral_score(self):
        score = calculate_experience_score(
            {},
            {"title": "Backend Developer"},
        )

        self.assertEqual(score, 70)

    def test_invalid_experience_returns_neutral_score(self):
        score = calculate_experience_score(
            {"years_of_experience": "two"},
            {"title": "Backend Developer"},
        )

        self.assertEqual(score, 70)

    def test_negative_experience_returns_neutral_score(self):
        score = calculate_experience_score(
            {"years_of_experience": -2},
            {"title": "Backend Developer"},
        )

        self.assertEqual(score, 70)

    def test_none_job_fields_do_not_raise_errors(self):
        score = calculate_experience_score(
            {"years_of_experience": 2},
            {
                "title": None,
                "description": None,
                "requirements": None,
            },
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


    def test_none_location_fields_do_not_raise_errors(self):
        result = classify_job_location({
            "location": None,
            "remote_type": "remote",
            "description": None,
            "requirements": None,
        })

        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )


    def test_country_mentions_do_not_automatically_exclude_kenya(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": (
                "Our team has colleagues in Africa, Morocco "
                "and South Africa."
            ),
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )


    def test_explicit_regional_restriction_overrides_worldwide_wording(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": (
                "We are a globally distributed team. "
                "Applicants must be based in the United States only."
            ),
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )


    def test_explicit_restriction_overrides_africa_eligibility(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": (
                "We hire across Africa. However, applicants must "
                "be based in the United States only."
            ),
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

    def test_us_based_applicants_only_is_restricted(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": "US-based applicants only.",
            "requirements": "",
        }

        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_residents_of_eu_only_is_restricted(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": "Residents of the EU only.",
            "requirements": "",
        }

        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_uk_work_authorization_does_not_imply_residence_restriction(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": "Must be authorized to work in the UK.",
            "requirements": "",
        }

        result = classify_job_location(job)
        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )

    def test_us_headquarters_does_not_imply_us_only_hiring(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": (
                "Our headquarters are in the United States. "
                "We hire remotely across the world."
            ),
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )

    def test_must_reside_in_uk_is_restricted(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": "Applicants must reside in the UK.",
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

    def test_eu_residents_only_is_restricted(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": "EU residents only.",
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_restricted",
        )

    def test_eu_based_team_does_not_imply_eu_only_hiring(self):
        job = {
            "location": "Remote",
            "remote_type": "remote",
            "description": (
                "Join our EU-based engineering team. "
                "We hire worldwide."
            ),
            "requirements": "",
        }

        result = classify_job_location(job)

        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )


    def test_united_states_based_applicants_only_is_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "Applicants must be based in the United States.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_remote_within_united_kingdom_is_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "Remote within the United Kingdom.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_european_union_residents_only_is_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "Residents of the European Union only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_not_restricted_to_us_is_not_classified_as_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "Remote role, not restricted to US applicants.",
        }
        result = classify_job_location(job)
        self.assertNotEqual(result["location_category"], "remote_restricted")


    def test_us_applicants_are_not_the_only_eligible_candidates(self):
        job = {
            "remote_type": "remote",
            "description": "US applicants are not the only eligible candidates.",
        }
        result = classify_job_location(job)
        self.assertNotEqual(result["location_category"], "remote_restricted")


    def test_not_us_only_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Worldwide applicants welcome, not US-only.",
        }
        result = classify_job_location(job)
        self.assertNotEqual(result["location_category"], "remote_restricted")

    def test_not_us_only_with_space_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": (
                "Worldwide applicants welcome, not US only."
            ),
        }
        result = classify_job_location(job)
        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )

    def test_not_uk_only_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Worldwide applicants welcome, not UK only.",
        }
        result = classify_job_location(job)
        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )

    def test_not_eu_only_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Worldwide applicants welcome, not EU only.",
        }
        result = classify_job_location(job)
        self.assertEqual(
            result["location_category"],
            "remote_worldwide",
        )


    def test_us_applicants_only_remains_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "This role is open to US applicants only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_applicants_must_reside_in_us_only(self):
        job = {
            "remote_type": "remote",
            "description": "Applicants must reside in the United States only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")


    def test_only_candidates_based_in_uk_are_eligible(self):
        job = {
            "remote_type": "remote",
            "description": "Only candidates based in the United Kingdom are eligible.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_us_only_restriction_overrides_worldwide_hiring(self):
        job = {
            "remote_type": "remote",
            "description": (
                "We hire worldwide. "
                "Applicants must be based in the United States only."
            ),
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_us_based_candidates_only_is_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "US-based candidates only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_candidates_must_be_located_in_us(self):
        job = {
            "remote_type": "remote",
            "description": "Candidates must be located in the United States.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_us_work_authorization_does_not_imply_residence_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Applicants must be authorized to work in the United States.",
        }
        result = classify_job_location(job)
        self.assertNotEqual(result["location_category"], "remote_restricted")

    def test_us_residence_requirement_is_restricted(self):
        job = {
            "remote_type": "remote",
            "description": "Applicants must reside in the United States.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_explicit_kenya_exclusion_overrides_kenya_location(self):
        job = {
            "location": "Nairobi, Kenya",
            "remote_type": "remote",
            "description": "Kenya is not eligible for this role.",
        }

        result = classify_job_location(job)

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
        self.assertEqual(
            result["technical_match_score"],
            result["score_breakdown"]["skills"],
        )

    def test_required_skills_as_strings_are_included_in_matching(self):
        job = {
            "title": "Backend Developer",
            "description": "Build backend applications.",
            "requirements": "",
            "required_skills": ["Python", "Django", "Redis"],
            "location": "Nairobi, Kenya",
            "remote_type": "onsite",
        }

        result = match_one_job(self.candidate, job)

        self.assertIn("Python", result["strengths"])
        self.assertIn("Django", result["strengths"])
        self.assertIn("Redis", result["gaps"])

    def test_required_skills_as_dictionaries_are_included_in_matching(self):
        job = {
            "title": "Backend Developer",
            "description": "Build backend applications.",
            "requirements": "",
            "required_skills": [
                {"name": "Python"},
                {"name": "Django"},
                {"name": "Redis"},
            ],
            "location": "Nairobi, Kenya",
            "remote_type": "onsite",
        }

        result = match_one_job(self.candidate, job)

        self.assertIn("Python", result["strengths"])
        self.assertIn("Django", result["strengths"])
        self.assertIn("Redis", result["gaps"])

    def test_restricted_remote_job_is_not_a_strong_recommendation(self):
        job = {
            "title": "Backend Developer",
            "description": (
                "Python Django PostgreSQL Docker. "
                "Kenya is not eligible for this role."
            ),
            "requirements": "",
            "location": "",
            "remote_type": "remote",
        }

        result = match_one_job(self.candidate, job)

        self.assertGreaterEqual(result["match_score"], 90)
        self.assertEqual(result["location_category"], "remote_restricted")
        self.assertLess(result["overall_priority_score"], 80)
        self.assertEqual(result["recommendation"], "potential_match")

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


    def test_none_job_fields_do_not_crash_matching(self):
        job = {
            "title": None,
            "description": None,
            "requirements": None,
            "location": None,
            "remote_type": "remote",
        }

        result = match_one_job(self.candidate, job)

        self.assertIsNotNone(result)
        self.assertEqual(
            result["location_category"],
            "remote_eligibility_unclear",
        )

    def test_invalid_experience_does_not_crash_seniority_matching(self):
        candidate = {
            **self.candidate,
            "years_of_experience": "two",
        }

        job = {
            "title": "Senior Backend Developer",
            "description": "Python Django PostgreSQL Docker",
            "requirements": "",
            "location": "Remote",
            "remote_type": "remote",
        }

        result = match_one_job(candidate, job)
        self.assertIsNotNone(result)


    def test_missing_experience_is_not_treated_as_zero_for_seniority_cap(self):
        candidate = {
            key: value
            for key, value in self.candidate.items()
            if key != "years_of_experience"
        }

        job = {
            "title": "Senior Backend Developer",
            "description": "Python Django PostgreSQL Docker",
            "requirements": "",
            "location": "Remote",
            "remote_type": "remote",
        }

        result = match_one_job(candidate, job)
        self.assertGreater(result["match_score"], 69)

    def test_string_candidate_skills_are_parsed(self):
        candidate = {
            "skills": "Python, Django, PostgreSQL"
        }

        skills = candidate_skill_set(candidate)

        self.assertTrue(
            any(skill.lower() == "python" for skill in skills)
        )
        self.assertTrue(
            any(skill.lower() == "django" for skill in skills)
        )
        self.assertTrue(
            any(skill.lower() == "postgresql" for skill in skills)
        )

from django.test import SimpleTestCase


class LocationEdgeCaseTests(SimpleTestCase):

    def test_not_canada_only_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Worldwide applicants welcome, not Canada only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_worldwide")

    def test_not_australia_only_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": "Worldwide applicants welcome, not Australia only.",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_worldwide")

    def test_restriction_in_location_field_is_detected(self):
        job = {
            "location": "Remote - US only",
            "remote_type": "remote",
            "description": "",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_kenya_exclusion_overrides_worldwide_eligibility(self):
        job = {
            "remote_type": "remote",
            "description": (
                "We hire worldwide. However, Kenya is not eligible."
            ),
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_specific_regional_restriction_overrides_worldwide_eligibility(self):
        job = {
            "remote_type": "remote",
            "description": (
                "We hire worldwide, but applicants must be based "
                "in the United States."
            ),
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "remote_restricted")

    def test_missing_and_unrecognized_remote_types_are_unknown(self):
        for remote_type in (None, "", "flexible"):
            with self.subTest(remote_type=remote_type):
                job = {
                    "location": "",
                    "remote_type": remote_type,
                    "description": "",
                }
                result = classify_job_location(job)
                self.assertEqual(
                    result["location_category"],
                    "location_unknown",
                )

    def test_hybrid_job_without_location_is_unknown(self):
        job = {
            "remote_type": "hybrid",
            "location": "",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "location_unknown")

    def test_onsite_job_without_location_is_unknown(self):
        job = {
            "remote_type": "onsite",
            "location": "",
        }
        result = classify_job_location(job)
        self.assertEqual(result["location_category"], "location_unknown")


    def test_not_only_us_applicants_does_not_imply_restriction(self):
        job = {
            "remote_type": "remote",
            "description": (
                "We welcome not only US applicants, but applicants "
                "from other countries too."
            ),
        }
        result = classify_job_location(job)
        self.assertNotEqual(result["location_category"], "remote_restricted")
