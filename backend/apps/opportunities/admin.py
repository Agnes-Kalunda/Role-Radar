from django.contrib import admin
from .models import Company, Opportunity, OpportunitySkill


class OpportunitySkillInline(admin.TabularInline):
    model = OpportunitySkill
    extra = 1


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "location", "website")
    search_fields = ("name", "industry", "location")


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "employment_type",
        "remote_type",
        "status",
        "posted_at",
    )

    list_filter = (
        "status",
        "employment_type",
        "remote_type",
        "salary_currency",
    )

    search_fields = (
        "title",
        "company__name",
        "location",
        "description",
    )

    inlines = [OpportunitySkillInline]
    date_hierarchy = "posted_at"


@admin.register(OpportunitySkill)
class OpportunitySkillAdmin(admin.ModelAdmin):
    list_display = ("opportunity", "skill", "is_required")
    list_filter = ("is_required", "skill__category")




from .models import CompanyResearch

@admin.register(CompanyResearch)
class CompanyResearchAdmin(admin.ModelAdmin):
    list_display = ("company", "researched_at")
    search_fields = ("company__name", "summary")
    readonly_fields = ("researched_at",)
