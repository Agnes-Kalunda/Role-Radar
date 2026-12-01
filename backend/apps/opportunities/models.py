from django.db import models
from django.db.models import Q


class Company(models.Model):
    name = models.CharField(max_length=255, unique=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    industry = models.CharField(max_length=150, blank=True)
    location = models.CharField(max_length=255, blank=True)

    linkedin_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name


class Opportunity(models.Model):

    EMPLOYMENT_TYPES = [
        ("full_time", "Full Time"),
        ("part_time", "Part Time"),
        ("contract", "Contract"),
        ("internship", "Internship"),
        ("freelance", "Freelance"),
    ]

    REMOTE_TYPES = [
	    ("remote", "Remote"),
	    ("hybrid", "Hybrid"),
	    ("onsite", "On-site"),
	    ("unknown", "Not specified"),
	]
    STATUS_CHOICES = [
        ("active", "Active"),
        ("expired", "Expired"),
        ("closed", "Closed"),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="opportunities"
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True)

    location = models.CharField(max_length=255, blank=True)

    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPES,
        default="full_time"
    )

    remote_type = models.CharField(
        max_length=20,
        choices=REMOTE_TYPES,
        default="unknown"
    )

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_currency = models.CharField(
        max_length=3,
        default="USD"
    )

    source = models.CharField(max_length=100)
    external_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    source_url = models.URLField(max_length=1000)
    application_url = models.URLField(max_length=1000, blank=True)

    required_skills = models.ManyToManyField(
        "profiles.Skill",
        through="OpportunitySkill",
        related_name="opportunities",
        blank=True
    )

    posted_at = models.DateTimeField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )

    discovered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-posted_at", "-discovered_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_id"],
                condition=Q(external_id__isnull=False),
                name="unique_source_external_job"
            )
        ]
        indexes = [
            models.Index(fields=["status", "posted_at"]),
            models.Index(fields=["remote_type", "employment_type"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.company.name}"


class OpportunitySkill(models.Model):
    opportunity = models.ForeignKey(
        Opportunity,
        on_delete=models.CASCADE,
        related_name="skill_requirements"
    )

    skill = models.ForeignKey(
        "profiles.Skill",
        on_delete=models.CASCADE,
        related_name="job_requirements"
    )

    is_required = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["opportunity", "skill"],
                name="unique_opportunity_skill"
            )
        ]

    def __str__(self):
        return f"{self.opportunity.title} - {self.skill.name}"




class CompanyResearch(models.Model):
    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name="research",
    )
    summary = models.TextField(blank=True)
    products_services = models.JSONField(default=list, blank=True)
    engineering_relevance = models.TextField(blank=True)
    technology_signals = models.JSONField(default=list, blank=True)
    questions_to_ask = models.JSONField(default=list, blank=True)
    evidence_notes = models.TextField(blank=True)
    sources = models.JSONField(default=list, blank=True)
    researched_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Research: {self.company.name}"
