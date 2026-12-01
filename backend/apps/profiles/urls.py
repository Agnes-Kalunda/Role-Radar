
from django.urls import path
from .views import ResumeUploadView, ResumeApprovalView

urlpatterns = [
    path("resume/upload/", ResumeUploadView.as_view(), name="resume-upload"),
    path("resume/approve/", ResumeApprovalView.as_view(), name="resume-approve"),
]
