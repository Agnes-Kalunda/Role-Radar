from django.contrib import admin
from .models import (
    CandidateProfile,
    Skill,
    CandidateSkill,
    WorkExperience,
    Education,
)


class CandidateSkillInline(admin.TabularInline):
    model = CandidateSkill
    extra = 1


class WorkExperienceInline(admin.TabularInline):
    model = WorkExperience
    extra = 1


class EducationInline(admin.TabularInline):
    model = Education
    extra = 1


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "headline", "location", "created_at")
    search_fields = ("user__username", "headline", "location")

    inlines = [
        CandidateSkillInline,
        WorkExperienceInline,
        EducationInline,
    ]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(CandidateSkill)
class CandidateSkillAdmin(admin.ModelAdmin):
    list_display = ("profile", "skill", "proficiency")
    list_filter = ("proficiency", "skill__category")


@admin.register(WorkExperience)
class WorkExperienceAdmin(admin.ModelAdmin):
    list_display = ("job_title", "company", "profile", "is_current")


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("qualification", "institution", "profile")
