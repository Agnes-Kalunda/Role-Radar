from django.db import models
from django.utils import timezone


class JobApplication(models.Model):

    STATUS_CHOICES = [
        ("saved", "Saved"),
        ("preparing", "Preparing"),
        ("applied", "Applied"),
        ("assessment", "Assessment"),
        ("interview", "Interview"),
        ("offer", "Offer"),
        ("rejected", "Rejected"),
        ("withdrawn", "Withdrawn"),
    ]

    profile = models.ForeignKey(
        "profiles.CandidateProfile",
        on_delete=models.CASCADE,
        related_name="applications"
    )

    opportunity = models.ForeignKey(
        "opportunities.Opportunity",
        on_delete=models.CASCADE,
        related_name="applications"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="saved"
    )

    applied_at = models.DateTimeField(null=True, blank=True)

    cover_letter = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    last_follow_up_at = models.DateTimeField(null=True, blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "opportunity"],
                name="unique_candidate_job_application"
            )
        ]

    def __str__(self):
        return f"{self.profile.user.username} - {self.opportunity.title}"


class ApplicationActivity(models.Model):

    ACTIVITY_TYPES = [
        ("note", "Note"),
        ("status_change", "Status Change"),
        ("interview", "Interview"),
        ("assessment", "Assessment"),
        ("follow_up", "Follow-up"),
        ("offer", "Offer"),
        ("rejection", "Rejection"),
    ]

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="activities"
    )

    activity_type = models.CharField(
        max_length=20,
        choices=ACTIVITY_TYPES
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    occurred_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]

    def __str__(self):
        return f"{self.application} - {self.title}"



class ApplicationPreparation(models.Model):
    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="preparation",
    )
    cover_letter = models.TextField(blank=True)
    fit_summary = models.TextField(blank=True)
    strengths = models.JSONField(default=list, blank=True)
    gaps = models.JSONField(default=list, blank=True)
    cv_suggestions = models.JSONField(default=list, blank=True)
    interview_questions = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preparation: {self.application}"
