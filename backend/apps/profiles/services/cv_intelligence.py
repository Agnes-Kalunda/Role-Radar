import re


SKILL_CATEGORIES = {
    "technical": [
        "Python", "PHP", "JavaScript", "TypeScript", "Java",
        "C++", "C#", "HTML", "CSS", "SQL", "Node.js",
        "REST APIs", "API development", "system design",
        "data analysis", "HTML5", "CSS3", "TDD", "microservices architecture", "requirements analysis", "code review", "software architecture",
    ],
    "framework": [
        "Django", "FastAPI", "Flask", "Laravel", "React",
        "Vue.js", "Vue", "Next.js", "Three.js", "Tailwind CSS",
        "Bootstrap", "Django REST Framework", "Material UI",
    ],
    "database": [
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis",
    ],
    "tool": [
        "Git", "GitHub", "Docker", "Linux", "AWS EC2", "AWS",
        "Linode", "Nginx", "GitHub Actions", "CI/CD",
        "Postman", "Odoo", "WhatsApp Business API", "SMS gateways",
    ],
    "soft": [
        "communication", "problem solving", "teamwork",
        "leadership", "technical writing", "Agile", "Scrum",
    ],
    "language": ["English", "Swahili"],
}


HEADINGS = {
    "professional summary",
    "summary",
    "profile",
    "about me",
    "career objective",
    "key achievements",
    "core technical skills",
    "technical skills",
    "professional experience",
    "work experience",
    "employment history",
    "notable projects and open source contributions",
    "additional experience",
    "education & certifications",
    "education",
    "professional references",
}


MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December|"
    "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)

DATE_TEXT = rf"(?:{MONTHS})\s+\d{{4}}|\d{{4}}-\d{{2}}-\d{{2}}"

ROLE_PATTERN = re.compile(
    rf"^(?P<title>.*?)\s*\|\s*(?P<company>.+?)\s*,?\s+"
    rf"(?P<start>{DATE_TEXT})\s*[-–—]\s*"
    rf"(?P<end>Present|Current|Now|{DATE_TEXT})$",
    re.IGNORECASE,
)


def clean_text(value):
    value = (value or "").replace("\x7f", " • ")
    value = re.sub(r"[\x00-\x1f\x80-\x9f]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip(" \t\r\n.,;:|")

def normalized_heading(line):
    return clean_text(line).lower().rstrip(":")


def find_section_lines(text, section_heading):
    lines = text.splitlines()
    start = None

    for index, line in enumerate(lines):
        if normalized_heading(line) == section_heading:
            start = index + 1
            break

    if start is None:
        return []

    result = []

    for line in lines[start:]:
        heading = normalized_heading(line)

        if heading in HEADINGS:
            break

        result.append(line)

    return result


def find_email(text):
    match = re.search(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        text,
        re.IGNORECASE,
    )
    return match.group(0) if match else None


def find_phone(text):
    match = re.search(
        r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
        text,
    )

    if not match:
        return None

    phone = re.sub(r"[^\d+]", "", match.group(0))

    return phone if len(re.sub(r"\D", "", phone)) >= 9 else None


def find_name(lines):
    ignored = (
        "curriculum vitae", "resume", "résumé",
        "professional summary", "software developer",
        "contact", "profile",
    )

    for line in lines[:8]:
        candidate = clean_text(line)

        if not candidate:
            continue

        if any(word in candidate.lower() for word in ignored):
            continue

        candidate = re.sub(
            r"^(name|full name)\s*:\s*",
            "",
            candidate,
            flags=re.IGNORECASE,
        )

        candidate = clean_text(candidate)

        if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{2,80}", candidate):
            return candidate.title()

    return None


def find_headline(text):
    patterns = [
        r"(?im)^Profession\s*:\s*(.+)$",
        r"(?im)^Headline\s*:\s*(.+)$",
        r"(?im)^Title\s*:\s*(.+)$",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return clean_text(match.group(1))

    return None


def find_years_of_experience(text):
    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+of\s+(?:professional\s+)?experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+professional\s+experience",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))

    return 0


def extract_skills(text):
    found = {}

    for category, skills in SKILL_CATEGORIES.items():
        for skill in skills:
            pattern = (
                r"(?<![A-Za-z0-9+#])"
                + re.escape(skill)
                + r"(?![A-Za-z0-9+#])"
            )

            if not re.search(pattern, text, re.IGNORECASE):
                continue

            # Avoid duplicate Vue and Vue.js entries.
            if skill == "Vue" and re.search(
                r"\bVue\.js\b", text, re.IGNORECASE
            ):
                continue

            found[skill.lower()] = {
                "name": skill,
                "category": category,
                "proficiency": "intermediate",
                "years_of_experience": None,
            }

    return sorted(found.values(), key=lambda item: item["name"].lower())


def extract_work_experience(text):
    lines = find_section_lines(text, "professional experience")

    if not lines:
        lines = find_section_lines(text, "work experience")

    if not lines:
        return []

    role_positions = []

    for index, line in enumerate(lines):
        match = ROLE_PATTERN.match(clean_text(line))

        if match:
            role_positions.append((index, match))

    if not role_positions:
        return []

    roles = []

    for index, (line_position, match) in enumerate(role_positions):
        title = clean_text(match.group("title"))
        company = clean_text(match.group("company"))

        # The PDF text extraction may place achievements before
        # their corresponding job headings.
        if index == 0:
            description_lines = lines[:line_position]

            # Split the preceding achievements when the next
            # employer's name appears in the text.
            if len(role_positions) > 1:
                next_company = role_positions[1][1].group("company")
                aliases = [next_company]

                parenthetical = re.findall(
                    r"\((.*?)\)", next_company
                )
                aliases.extend(parenthetical)

                split_position = None

                for bullet_index, bullet in enumerate(description_lines):
                    if any(
                        alias.lower() in bullet.lower()
                        for alias in aliases
                    ):
                        split_position = bullet_index
                        break

                if split_position is not None:
                    description_lines = description_lines[:split_position]

        else:
            description_lines = lines[line_position + 1:]

            for next_position, _ in role_positions[index + 1:]:
                description_lines = lines[
                    line_position + 1:next_position
                ]
                break

        description = clean_text(" ".join(description_lines))

        end_value = match.group("end")
        is_current = end_value.lower() in {
            "present", "current", "now"
        }

        roles.append({
            "job_title": title,
            "company": company,
            "location": "",
            "description": description,
            # Preserve the original CV dates without inventing days.
            "start_date": None,
            "end_date": None,
            "start_date_text": clean_text(match.group("start")),
            "end_date_text": clean_text(end_value),
            "is_current": is_current,
        })

    return roles


def extract_education(text):
    lines = find_section_lines(text, "education & certifications")

    if not lines:
        lines = find_section_lines(text, "education")

    if not lines:
        return []

    for index, line in enumerate(lines):
        if "moringa school" in line.lower():
            parts = [clean_text(part) for part in line.split("|")]

            qualification = parts[0] if parts else ""
            institution = parts[1] if len(parts) > 1 else ""

            description = clean_text(
                " ".join(lines[index + 1:])
            )

            date_range = re.compile(
                rf"(?P<start>{DATE_TEXT})\s*[-–—]\s*"
                rf"(?P<end>{DATE_TEXT})",
                re.IGNORECASE,
            )

            date_text = " | ".join(parts[2:])
            date_match = date_range.search(date_text)

            return [{
                "institution": institution,
                "qualification": qualification,
                "field_of_study": "",
                "start_date": None,
                "end_date": None,
                "start_date_text": (
                    clean_text(date_match.group("start"))
                    if date_match else ""
                ),
                "end_date_text": (
                    clean_text(date_match.group("end"))
                    if date_match else ""
                ),
                "description": description,
            }]

    # Keep unknown education details for manual review.
    return [{
        "institution": "",
        "qualification": "",
        "field_of_study": "",
        "start_date": None,
        "end_date": None,
        "start_date_text": "",
        "end_date_text": "",
        "description": clean_text(" ".join(lines)),
    }]


def extract_candidate_information(resume_text):
    if not resume_text or not resume_text.strip():
        raise ValueError("The CV does not contain readable text.")

    lines = resume_text.splitlines()

    summary_lines = find_section_lines(
        resume_text, "professional summary"
    )

    summary = clean_text(" ".join(summary_lines))

    return {
        "full_name": find_name(lines),
        "email": find_email(resume_text),
        "phone_number": find_phone(resume_text),
        "headline": find_headline(resume_text),
        "summary": summary or None,
        "location": None,
        "years_of_experience": find_years_of_experience(resume_text),
        "skills": extract_skills(resume_text),
        "work_experience": extract_work_experience(resume_text),
        "education": extract_education(resume_text),
    }
