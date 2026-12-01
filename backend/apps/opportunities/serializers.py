from rest_framework import serializers

from .models import Opportunity


class OpportunitySerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )

    required_skills = serializers.SerializerMethodField()

    class Meta:
        model = Opportunity
        fields = [
            "id",
            "title",
            "company",
            "company_name",
            "description",
            "requirements",
            "location",
            "employment_type",
            "remote_type",
            "salary_min",
            "salary_max",
            "salary_currency",
            "source",
            "source_url",
            "application_url",
            "required_skills",
            "posted_at",
            "deadline",
            "status",
            "discovered_at",
        ]

    def get_required_skills(self, obj):
        return [
            item.skill.name
            for item in obj.skill_requirements.all()
        ]