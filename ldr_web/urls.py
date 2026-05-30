from django.urls import path

from .views import RelationshipLoginView, RelationshipLogoutView, home, question_action, submit_question

urlpatterns = [
	path('', home, name='home'),
	path('login/', RelationshipLoginView.as_view(), name='login'),
	path('logout/', RelationshipLogoutView.as_view(), name='logout'),
	path('questions/<int:question_id>/action/', question_action, name='question_action'),
	path('questions/submit/', submit_question, name='submit_question'),
]
