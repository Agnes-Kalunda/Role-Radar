from django.db import models
from django.contrib.auth.models import User


class CandidateProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="candidate_profile"
    )

    headline = models.CharField(max_length=255, blank=True)
    summary = models.TextField(blank=True)

    phone_number = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=255, blank=True)

    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)

    resume = models.FileField(
        upload_to="resumes/",
        blank=True,
        null=True
    )

    years_of_experience = models.PositiveSmallIntegerField(
        default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Skill(models.Model):
    CATEGORY_CHOICES = [
        ("technical", "Technical"),
        ("framework", "Framework"),
        ("database", "Database"),
        ("tool", "Tool"),
        ("soft", "Soft Skill"),
        ("language", "Language"),
    ]

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="technical"
    )

    def __str__(self):
        return self.name


class CandidateSkill(models.Model):
    PROFICIENCY_CHOICES = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
        ("expert", "Expert"),
    ]

    profile = models.ForeignKey(
        CandidateProfile,
        on_delete=models.CASCADE,
        related_name="skills"
    )

    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="candidates"
    )

    proficiency = models.CharField(
        max_length=20,
        choices=PROFICIENCY_CHOICES,
        default="intermediate"
    )

    years_of_experience = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "skill"],
                name="unique_candidate_skill"
            )
        ]

    def __str__(self):
        return f"{self.profile.user.username} - {self.skill.name}"


class WorkExperience(models.Model):
    profile = models.ForeignKey(
        CandidateProfile,
        on_delete=models.CASCADE,
        related_name="work_experiences"
    )

    job_title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    location = models.CharField(max_length=255, blank=True)

    description = models.TextField(blank=True)

    # Exact dates are optional because CVs often provide only month/year.
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    # Preserve the original date information from the CV.
    start_date_text = models.CharField(max_length=50, blank=True)
    end_date_text = models.CharField(max_length=50, blank=True)

    is_current = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.job_title} at {self.company}"


class Education(models.Model):
    profile = models.ForeignKey(
        CandidateProfile,
        on_delete=models.CASCADE,
        related_name="education"
    )

    institution = models.CharField(max_length=255)
    qualification = models.CharField(max_length=255)
    field_of_study = models.CharField(max_length=255, blank=True)

    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    # Preserve month/year dates when exact dates are unavailable.
    start_date_text = models.CharField(max_length=50, blank=True)
    end_date_text = models.CharField(max_length=50, blank=True)

    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-end_date"]

    def __str__(self):
        return f"{self.qualification} - {self.institution}"
