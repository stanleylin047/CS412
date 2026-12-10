from django.urls import path
from .views import (MatchListView, MatchDetailView, LossTagCreateView, loss_analysis, 
                    practice_plan_list, PracticePlanDetailView, PracticeResultCreateView, 
                    complete_practice_plan, generate_practice_plans, MatchCreateView)


app_name = "project"

urlpatterns = [
    path('', MatchListView.as_view(), name="match"),
    path('<int:pk>/', MatchDetailView.as_view(), name="match_detail"),
    path('<int:pk>/loss-tag/add/', LossTagCreateView.as_view(), name="loss_tag_create"),
    path('analysis/', loss_analysis, name="loss_analysis"),
    path('practice-plan/', practice_plan_list, name="practice_plan_list"),
    path('practice-plan/<int:pk>/', PracticePlanDetailView.as_view(), name="practice_plan_detail"),
    path('practice-plan/<int:pk>/log/', PracticeResultCreateView.as_view(), name="practice_result_create"),
    path('practice-plan/<int:pk>/complete/', complete_practice_plan, name="practice_plan_complete"),
    path('practice-plan/generate/', generate_practice_plans, name="practice_plan_generate"),
    path("upload/", MatchCreateView.as_view(), name="match_create"),
]
