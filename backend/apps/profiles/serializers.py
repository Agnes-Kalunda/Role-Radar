from rest_framework import serializers


class ResumeUploadSerializer(serializers.Serializer):

    resume = serializers.FileField()

    def validate_resume(self, file):

        allowed_extensions = [".pdf", ".docx"]

        filename = file.name.lower()

        if not any(
            filename.endswith(extension)
            for extension in allowed_extensions
        ):
            raise serializers.ValidationError(
                "Upload a PDF or DOCX file."
            )

        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "CV file size must not exceed 5 MB."
            )

        if file.size == 0:
            raise serializers.ValidationError(
                "The uploaded file is empty."
            )

        return file




from rest_framework import serializers


class SkillApprovalSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    category = serializers.ChoiceField(
        choices=[
            "technical", "framework", "database",
            "tool", "soft", "language"
        ],
        default="technical",
        required=False,
    )
    proficiency = serializers.ChoiceField(
        choices=["beginner", "intermediate", "advanced", "expert"],
        default="intermediate",
        required=False,
    )
    years_of_experience = serializers.DecimalField(
        max_digits=4,
        decimal_places=1,
        min_value=0,
        default=0,
        required=False,
        allow_null=True,
    )

    def validate_years_of_experience(self, value):
        return value if value is not None else 0


class WorkExperienceApprovalSerializer(serializers.Serializer):
    job_title = serializers.CharField(max_length=255)
    company = serializers.CharField(max_length=255)
    location = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        allow_null=True,
        default="",
    )

    def validate_location(self, value):
        return value or ""
    description = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    start_date_text = serializers.CharField(
        max_length=50, required=False, allow_blank=True
    )
    end_date_text = serializers.CharField(
        max_length=50, required=False, allow_blank=True
    )
    is_current = serializers.BooleanField(default=False, required=False)


class EducationApprovalSerializer(serializers.Serializer):
    institution = serializers.CharField(max_length=255)
    qualification = serializers.CharField(max_length=255)
    field_of_study = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    start_date_text = serializers.CharField(
        max_length=50, required=False, allow_blank=True
    )
    end_date_text = serializers.CharField(
        max_length=50, required=False, allow_blank=True
    )
    description = serializers.CharField(required=False, allow_blank=True)


class ResumeApprovalSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone_number = serializers.CharField(max_length=30, required=False, allow_blank=True)
    headline = serializers.CharField(max_length=255, required=False, allow_blank=True)
    summary = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        allow_null=True,
        default="",
    )
    years_of_experience = serializers.IntegerField(
        min_value=0, max_value=32767, required=False
    )

    skills = SkillApprovalSerializer(many=True, required=False)
    work_experience = WorkExperienceApprovalSerializer(many=True, required=False)
    education = EducationApprovalSerializer(many=True, required=False)

    def validate(self, attrs):
        attrs["location"] = attrs.get("location") or ""
        return attrs
