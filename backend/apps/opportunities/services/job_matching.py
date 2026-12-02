import re


SKILL_ALIASES = {
    "Python": ["python"],
    "Django": ["django"],
    "Django REST Framework": ["django rest framework", "drf"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "PHP": ["php"],
    "Laravel": ["laravel"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "React": ["react", "react.js", "reactjs"],
    "Vue.js": ["vue.js", "vuejs", "vue"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "SQLite": ["sqlite"],
    "MongoDB": ["mongodb"],
    "Redis": ["redis"],
    "REST APIs": ["rest api", "rest apis", "restful api", "restful apis"],
    "GraphQL": ["graphql"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git"],
    "GitHub": ["github"],
    "GitHub Actions": ["github actions"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous deployment"],
    "Linux": ["linux"],
    "Nginx": ["nginx"],
    "AWS": ["amazon web services", "aws"],
    "Azure": ["microsoft azure", "azure"],
    "GCP": ["google cloud platform", "gcp"],
    "Terraform": ["terraform"],
    "Jenkins": ["jenkins"],
    "Microservices": [
        "microservices",
        "microservice architecture",
        "microservices architecture",
    ],
        "API Development": [
        "api development",
        "api integration",
        "api design",
        "api implementation",
    ],
    "Automated Testing": ["automated testing", "test automation"],
    "Pytest": ["pytest"],
    "Selenium": ["selenium"],
    "Java": ["java"],
    "C#": ["c#", "c sharp"],
    ".NET": [".net", "dotnet"],
    "C++": ["c++"],
    "Go": ["golang"],
    "Ruby": ["ruby"],
    "Agile": ["agile"],
    "Scrum": ["scrum"],
    "Three.js": ["three.js", "threejs"],
    "Odoo": ["odoo"],
    "Linode": ["linode"],
    "SMS Gateways": ["sms gateway", "sms gateways"],
    "WhatsApp Business API": ["whatsapp business api"],
    "Technical Writing": ["technical writing"],
    "Requirements Analysis": ["requirements analysis"],
}


def normalize_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def build_alias_lookup():
    lookup = {}

    for canonical, aliases in SKILL_ALIASES.items():
        for alias in [canonical, *aliases]:
            lookup[normalize_text(alias)] = canonical

    return lookup


ALIAS_LOOKUP = build_alias_lookup()


def find_skills(text):
    """Find recognized skills using word-boundary matching."""
    text = normalize_text(text)
    found = set()

    for alias, canonical in ALIAS_LOOKUP.items():
        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

        if re.search(pattern, text, flags=re.IGNORECASE):
            found.add(canonical)

    return found


def candidate_skill_set(candidate):
    skills = set()
    raw_skills = candidate.get("skills") or []

    if isinstance(raw_skills, str):
        raw_skills = re.split(r"[,;|]", raw_skills)
    for item in raw_skills:
        name = (
            item.get("name", "")
            if isinstance(item, dict)
            else str(item)
        )

        canonical = ALIAS_LOOKUP.get(normalize_text(name))

        if canonical:
            skills.add(canonical)

    # Backend frameworks are relevant evidence for API development.
    if skills.intersection({"Django", "Flask", "Laravel"}):
        skills.add("API Development")

    return skills

def classify_role(title):
    """
    Classify the actual job title rather than relying on technologies
    mentioned somewhere in the description.
    """
    title = normalize_text(title)

    # Direct software development roles.
    software_roles = [
        "software engineer",
        "software developer",
        "software development",
        "backend developer",
        "backend engineer",
        "back-end developer",
        "back-end engineer",
        "frontend developer",
        "frontend engineer",
        "front-end developer",
        "front-end engineer",
        "full stack developer",
        "full-stack developer",
        "full stack engineer",
        "full-stack engineer",
        "web developer",
        "application developer",
        "python developer",
        "api developer",
        "mobile developer",
        "mobile engineer",
    ]

    if any(term in title for term in software_roles):
        return "software", 100

    # Software quality and infrastructure roles.
    if any(term in title for term in [
        "software test",
        "software tester",
        "test automation",
        "automation engineer",
        "quality assurance engineer",
        "qa engineer",
        "qa automation",
        "sdet",
        "devops",
        "site reliability",
        "platform engineer",
        "cloud engineer",
        "infrastructure engineer",
        "systems administrator",
        "system administrator",
    ]):
        return "adjacent", 80

    # Technical support and application operations.
        # API, developer advocacy, integrations and technical support.
    if any(term in title for term in [
        "api advocate",
        "developer advocate",
        "developer relations",
        "api specialist",
        "api support",
        "integration specialist",
        "integration engineer",
        "application support",
        "technical support engineer",
        "it support engineer",
        "systems support",
        "production support",
        "technical operations engineer",
    ]):
        return "support", 70

    # Data and AI roles are related but not automatically software roles.
    if any(term in title for term in [
        "data engineer",
        "machine learning engineer",
        "ai engineer",
        "artificial intelligence engineer",
        "automation specialist",
        "data automation",
        "analytics engineer",
    ]):
        return "data_ai", 70

    return "unrelated", 0


def calculate_experience_score(candidate, job):
    raw_years = candidate.get("years_of_experience")

    try:
        candidate_years = float(raw_years)
        if candidate_years < 0:
            candidate_years = None
    except (TypeError, ValueError):
        candidate_years = None

    title = normalize_text(job.get("title"))
    description = normalize_text(job.get("description"))
    requirements = normalize_text(job.get("requirements"))

    text = f"{title} {description} {requirements}"

    seniority_terms = [
        "senior",
        "lead",
        "principal",
        "staff engineer",
        "engineering manager",
        "head of",
        "director",
        "chief",
    ]

    junior_terms = [
        "junior",
        "entry level",
        "entry-level",
        "graduate",
        "intern",
        "trainee",
    ]

    patterns = [
        r"(?:at least|minimum of|min\.?)\s*(\d+)\s*\+?\s*years?",
        r"(\d+)\s*-\s*\d+\s+years?\s+(?:of\s+)?experience",
        r"(\d+)\s*\+?\s+years?\s+(?:of\s+)?(?:professional\s+)?experience",
    ]

    required_years = None

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            required_years = int(match.group(1))
            break

    # Unknown candidate experience: use a neutral score.
    if candidate_years is None:
        return 70

    if required_years is not None:
        if required_years == 0:
            return 100

        return min(
            100,
            round(candidate_years / required_years * 100)
        )

    if any(term in title for term in seniority_terms):
        return 40 if candidate_years < 5 else 75

    if any(term in title for term in junior_terms):
        return 100

    return 70


def classify_job_location(job):
    """
    Classify work arrangement and geographic eligibility.
    Do not assume that remote means worldwide.
    """
    location = normalize_text(job.get("location", ""))
    remote_type = normalize_text(job.get("remote_type", ""))

    description = normalize_text(
        f"{job.get('description') or ''} "
        f"{job.get('requirements') or ''}"
    )

    kenya_locations = [
        "kenya", "nairobi", "mombasa", "kisumu", "nakuru",
        "eldoret", "kiambu", "thika", "nyeri", "machakos",
        "naivasha", "kakamega", "meru", "nanyuki", "kitale",
        "garissa", "kilifi", "malindi", "voi", "embu",
        "kericho", "bungoma", "muranga", "nyahururu",
    ]

    is_kenya_based = any(
        re.search(
            r"(?<!\w)" + re.escape(place) + r"(?!\w)",
            location,
        )
        for place in kenya_locations
    )

    explicit_kenya_exclusion = [
        r"not available in kenya",
        r"cannot hire in kenya",
        r"kenya is not eligible",
        r"kenya is not supported",
        r"excluding kenya",
        r"kenya is excluded",
        r"do not hire in kenya",
    ]

    kenya_excluded = any(
        re.search(pattern, description)
        for pattern in explicit_kenya_exclusion
    )

    if remote_type == "remote" and kenya_excluded:
        return {
            "location_category": "remote_restricted",
            "location_group": "restricted_remote",
            "location_accessibility_score": 15,
            "location_priority": 4,
            "location_explanation": (
                "The advertised hiring geography excludes or "
                "does not include Kenya."
            ),
        }

    if is_kenya_based:
        if remote_type == "remote":
            return {
                "location_category": "remote_kenya_africa",
                "location_group": "remote",
                "location_accessibility_score": 100,
                "location_priority": 1,
                "location_explanation": (
                    "The remote listing identifies Kenya as its location."
                ),
            }

        return {
            "location_category": "kenya_based",
            "location_group": "kenya_based",
            "location_accessibility_score": 100,
            "location_priority": 1,
            "location_explanation": "This opportunity is based in Kenya.",
        }

    if remote_type == "remote":
        restricted_region_names = (
            r"united states|usa|us|united kingdom|uk|"
            r"european union|europe|eu|latin america|south america|"
            r"middle east|new zealand|canada|australia|asia|"
            r"germany|netherlands|france|switzerland|ireland|"
            r"spain|italy|poland|sweden"
        )

        restriction_patterns = [
            rf"(?<!\bnot )\b(?:{restricted_region_names})\s+only\b",
            rf"(?<!\bnot )\bonly\s+(?:{restricted_region_names})\b",
            rf"\bmust be based in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bmust be located in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bapplicants must be based in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bcandidates must be based in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bremote within\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bremote in\s+(?:the\s+)?(?:{restricted_region_names})\s+only\b",
            rf"\b(?:{restricted_region_names})[- ]based (?:applicants|candidates) only\b",
            rf"\bapplicants must reside in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bapplicants must be located in\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\b(?:residents|citizens) of\s+(?:the\s+)?(?:{restricted_region_names}) only\b",
            rf"\b(?:{restricted_region_names}) residents only\b",
            rf"\b(?:hiring|employment) restricted to\s+(?:the\s+)?(?:{restricted_region_names})\b",
            rf"\bopen to\s+(?:the\s+)?(?:{restricted_region_names})\s+applicants only\b",
            rf"\bonly candidates based in\s+(?:the\s+)?(?:{restricted_region_names})\b",
        ]

        restriction_text = f"{location} {description}"

        restricted = any(
            re.search(pattern, restriction_text)
            for pattern in restriction_patterns
        )

        # Apply general geographic restrictions only afterwards.
        if restricted:
            return {
                "location_category": "remote_restricted",
                "location_group": "restricted_remote",
                "location_accessibility_score": 15,
                "location_priority": 4,
                "location_explanation": (
                    "The advertised hiring geography excludes or "
                    "does not include Kenya."
                ),
            }

        eligibility_patterns = [
            r"kenya-based",
            r"based in kenya",
            r"located in kenya",
            r"applicants in kenya",
            r"candidates in kenya",
            r"kenya applicants",
            r"africa-based",
            r"based in africa",
            r"located in africa",
            r"applicants in africa",
            r"candidates in africa",
            r"remote within africa",
            r"hire across africa",
            r"hiring across africa",
            r"hire.{0,40}across africa",
            r"hiring.{0,40}across africa",
        ]

        if any(
            re.search(pattern, description)
            for pattern in eligibility_patterns
        ):
            return {
                "location_category": "remote_kenya_africa",
                "location_group": "remote",
                "location_accessibility_score": 100,
                "location_priority": 1,
                "location_explanation": (
                    "The listing explicitly indicates Kenya or "
                    "Africa-based eligibility."
                ),
            }



        worldwide_patterns = [
            r"work from anywhere",
            r"anywhere in the world",
            r"worldwide remote",
            r"open worldwide",
            r"worldwide hiring",
            r"globally distributed team",
            r"global work model",
            r"fully remote.{0,40}global",
            r"global.{0,40}fully remote",
            r"hire anywhere in the world",
            r"remote from any country",
            r"hire remotely across the world",
            r"remote(?:ly)? across the world",
            r"hiring across the world",
            r"hire worldwide",
            r"hiring worldwide",
            r"\bworldwide applicants welcome\b",
        ]

        if any(
            re.search(pattern, description)
            for pattern in worldwide_patterns
        ):
            return {
                "location_category": "remote_worldwide",
                "location_group": "remote",
                "location_accessibility_score": 95,
                "location_priority": 2,
                "location_explanation": (
                    "The listing explicitly indicates a worldwide "
                    "or global remote work model."
                ),
            }



        return {
            "location_category": "remote_eligibility_unclear",
            "location_group": "remote",
            "location_accessibility_score": 55,
            "location_priority": 3,
            "location_explanation": (
                "Remote work is advertised, but eligibility for "
                "applicants in Kenya is not established."
            ),
        }

    if remote_type in ("onsite", "hybrid"):
        if not location:
            return {
                "location_category": "location_unknown",
                "location_group": "unknown",
                "location_accessibility_score": 30,
                "location_priority": 5,
                "location_explanation": (
                    "The work arrangement is specified, but the "
                    "job location is missing."
                ),
            }

        return {
            "location_category": "international_relocation",
            "location_group": "relocation",
            "location_accessibility_score": 20,
            "location_priority": 4,
            "location_explanation": (
                "This opportunity is based outside Kenya."
            ),
        }

    return {
        "location_category": "location_unknown",
        "location_group": "unknown",
        "location_accessibility_score": 30,
        "location_priority": 5,
        "location_explanation": (
            "The work arrangement or location needs verification."
        ),
    }


def match_one_job(candidate, job):
    candidate_skills = candidate_skill_set(candidate)

    role_category, role_score = classify_role(
        job.get("title", "")
    )

    job_text = " ".join(
        str(job.get(field) or "")
        for field in ("title", "description", "requirements")
    )

    required_skills = job.get("required_skills") or []

    if isinstance(required_skills, str):
        required_skills = re.split(r"[,;|]", required_skills)

    required_skill_text = " ".join(
        item.get("name", "") if isinstance(item, dict) else str(item)
        for item in required_skills
    )

    detected_job_skills = find_skills(
        f"{job_text} {required_skill_text}"
    )

    matched_skills = sorted(
        candidate_skills.intersection(detected_job_skills)
    )

    missing_skills = sorted(
        detected_job_skills.difference(candidate_skills)
    )

    # Do not let one incidental technology mention produce 100%.
    # At least three recognized skills are needed for full coverage.
    if detected_job_skills:
        denominator = max(3, len(detected_job_skills))

        skill_score = min(
            100,
            len(matched_skills) / denominator * 100
        )
    else:
        skill_score = 50

    experience_score = calculate_experience_score(
        candidate,
        job,
    )

    final_score = round(
        (skill_score * 0.55)
        + (role_score * 0.30)
        + (experience_score * 0.15)
    )

    # Non-technical roles cannot become strong matches merely
    # because they mention a candidate's technologies.
    if role_category == "unrelated":
        final_score = min(final_score, 39)

    # Seniority mismatch should not be hidden by a good skill score.
    title = normalize_text(job.get("title", ""))

    seniority_terms = [
        "senior",
        "lead",
        "principal",
        "staff engineer",
        "engineering manager",
        "head of",
        "director",
        "chief",
    ]

    raw_years = candidate.get("years_of_experience")

    try:
        candidate_years = float(raw_years)
        if candidate_years < 0:
            candidate_years = None
    except (TypeError, ValueError):
        candidate_years = None

    if (
        candidate_years is not None
        and any(term in title for term in seniority_terms)
        and candidate_years < 5
    ):
        final_score = min(final_score, 69)


    explanation = (
        f"Role category: {role_category}. "
        f"Matched {len(matched_skills)} of "
        f"{len(detected_job_skills)} recognized skills. "
    )

    if not detected_job_skills:
        explanation += (
            "The listing contains insufficient recognizable "
            "technical skill information."
        )

    if matched_skills:
        explanation += (
            " Matching skills: " + ", ".join(matched_skills) + "."
        )

    if missing_skills:
        explanation += (
            " Other recognized skills mentioned: "
            + ", ".join(missing_skills) + "."
        )

    location_data = classify_job_location(job)

    overall_priority_score = round(
        (final_score * 0.75)
        + (location_data["location_accessibility_score"] * 0.25)
    )

    if overall_priority_score >= 80:
        recommendation = "strong_match"
    elif overall_priority_score >= 60:
        recommendation = "potential_match"
    else:
        recommendation = "weak_match"

    return {
        "job": job,
        "match_score": final_score,
        "technical_match_score": round(skill_score),
        "recommendation": recommendation,
        "strengths": matched_skills,
        "gaps": missing_skills,
        "explanation": explanation,
        "location_category": location_data["location_category"],
        "location_group": location_data["location_group"],
        "location_priority": location_data["location_priority"],
        "location_accessibility_score": (
            location_data["location_accessibility_score"]
        ),
        "location_explanation": location_data["location_explanation"],
        "overall_priority_score": overall_priority_score,
        "score_breakdown": {
            "skills": round(skill_score),
            "role_relevance": role_score,
            "experience": experience_score,
        },
    }


def match_jobs_locally(candidate, jobs):
    """Rank jobs by technical relevance and geographic accessibility."""
    matches = [
        match_one_job(candidate, job)
        for job in jobs
    ]

    matches.sort(
        key=lambda item: (
            -item["overall_priority_score"],
            -item["technical_match_score"],
            item["location_priority"],
        )
    )

    return matches
