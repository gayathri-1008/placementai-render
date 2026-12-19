from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("api/state/", views.state, name="state"),
    path("api/resume/analyze/", views.analyze_resume, name="analyze_resume"),
    path("api/assessment/questions/", views.assessment_questions, name="assessment_questions"),
    path("api/assessment/submit/", views.submit_assessment, name="submit_assessment"),
    path("api/learning/path/", views.learning_path, name="learning_path"),
    path("api/learning/restore/", views.learning_restore, name="learning_restore"),
    path("api/learning/level/", views.learning_level, name="learning_level"),
    path("api/learning/learn-complete/", views.learning_learn_complete, name="learning_learn_complete"),
    path("api/learning/hint/", views.learning_hint, name="learning_hint"),
    path("api/learning/navigate/", views.learning_navigate, name="learning_navigate"),
    path("api/learning/answer/", views.learning_answer, name="learning_answer"),
    path("api/learning/retry/", views.learning_retry, name="learning_retry"),
    path("api/learning/summary/", views.learning_summary, name="learning_summary"),
    path("api/mock-interview/", views.start_interview, name="start_interview"),
    path("api/mock-interview/answer/", views.answer_interview, name="answer_interview"),
    path("api/roadmap/", views.roadmap, name="roadmap"),
    path("api/dashboard/", views.dashboard, name="dashboard"),
]
