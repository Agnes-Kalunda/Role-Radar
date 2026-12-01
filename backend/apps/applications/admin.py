from django.contrib import admin
from .models import JobApplication, ApplicationActivity


class ApplicationActivityInline(admin.TabularInline):
    model = ApplicationActivity
    extra = 0


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "opportunity",
        "status",
        "applied_at",
        "next_follow_up_at",
        "updated_at",
    )

    list_filter = ("status", "applied_at")
    search_fields = (
        "profile__user__username",
        "opportunity__title",
        "opportunity__company__name",
    )

    inlines = [ApplicationActivityInline]


@admin.register(ApplicationActivity)
class ApplicationActivityAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "activity_type",
        "title",
        "occurred_at",
    )

    list_filter = ("activity_type",)
    search_fields = ("title", "description")



from .models import ApplicationPreparation

if not admin.site.is_registered(ApplicationPreparation):
    admin.site.register(ApplicationPreparation)
