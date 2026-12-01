from django.urls import path
from .views import ApplicationPreparationView

urlpatterns = [
    path(
        "<int:application_id>/prepare/",
        ApplicationPreparationView.as_view(),
        name="application-prepare",
    ),
]
