from django.urls import path
from . import views, schedule_views

urlpatterns = [
    path("", views.home, name="home"),
    path("teacher/", views.dashboard, name="dashboard"),
    path("teacher/tests/new/", views.create_test, name="create_test"),
    path("teacher/tests/<str:slug>/schedule/", schedule_views.edit_schedule, name="edit_schedule"),
    path("teacher/tests/<str:slug>/questions/", views.edit_questions, name="edit_questions"),
    path("teacher/tests/<str:slug>/questions/<int:question_id>/delete/", views.delete_question, name="delete_question"),
    path("teacher/tests/<str:slug>/delete/", views.delete_test, name="delete_test"),
    path("teacher/tests/<str:slug>/", views.test_detail, name="test_detail"),
    path("teacher/tests/<str:slug>/participants/add/", views.add_candidate, name="add_candidate"),
    path("teacher/tests/<str:slug>/results.csv", views.export_results, name="export_results"),
    path("t/<str:slug>/", views.take_test, name="take_test"),
    path("certificate/<str:code>/", views.certificate, name="certificate"),
]
