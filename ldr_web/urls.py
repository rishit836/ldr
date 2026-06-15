from django.urls import path

from .views import (
	RelationshipLoginView,
	RelationshipLogoutView,
	add_bucket_list_item,
	answer_history,
	home,
	manage_question_action,
	manage_questions,
	question_action,
	submit_question,
	toggle_bucket_list_item,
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
	path('bucket-list/add/', add_bucket_list_item, name='add_bucket_list_item'),
	path('bucket-list/<int:item_id>/toggle/', toggle_bucket_list_item, name='toggle_bucket_list_item'),
]
