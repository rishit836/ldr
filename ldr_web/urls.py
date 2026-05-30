from django.urls import path

from .views import (
	RelationshipLoginView,
	RelationshipLogoutView,
	answer_history,
	home,
	manage_question_action,
	manage_questions,
	question_action,
	submit_question,
)

urlpatterns = [
	path('', home, name='home'),
	path('answers/', answer_history, name='answer_history'),
	path('questions/manage/', manage_questions, name='manage_questions'),
	path('login/', RelationshipLoginView.as_view(), name='login'),
	path('logout/', RelationshipLogoutView.as_view(), name='logout'),
	path('questions/<int:question_id>/action/', question_action, name='question_action'),
	path('questions/<int:question_id>/manage-action/', manage_question_action, name='manage_question_action'),
	path('questions/submit/', submit_question, name='submit_question'),
]
