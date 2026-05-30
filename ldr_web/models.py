from django.conf import settings
from django.db import models


class QuestionCategory(models.TextChoices):
	DEEP_CONVERSATIONS = 'deep_conversations', 'Deep Conversations'
	RELATIONSHIP_GROWTH = 'relationship_growth', 'Relationship Growth'
	FUTURE = 'future', 'Future'
	CHILDHOOD = 'childhood', 'Childhood'
	LOVE_LANGUAGE = 'love_language', 'Love Language'
	FEARS = 'fears', 'Fears'
	DREAMS = 'dreams', 'Dreams'
	FUN_QUESTIONS = 'fun_questions', 'Fun Questions'
	RANDOM = 'random', 'Random'


class QuestionSource(models.TextChoices):
	SYSTEM = 'system', 'SYSTEM'
	USER_SUBMITTED = 'user_submitted', 'USER_SUBMITTED'
	AI_GENERATED = 'ai_generated', 'AI_GENERATED'


class Question(models.Model):
	text = models.TextField(unique=True)
	category = models.CharField(max_length=64, choices=QuestionCategory.choices, db_index=True)
	source = models.CharField(max_length=32, choices=QuestionSource.choices, db_index=True)
	submitted_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name='submitted_questions',
	)
	created_at = models.DateTimeField(auto_now_add=True)
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self) -> str:
		return self.text[:80]


class QuestionLike(models.Model):
	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='question_likes')
	question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='likes')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		unique_together = ('user', 'question')


class QuestionAnswer(models.Model):
	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='question_answers')
	question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
	answer_text = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		unique_together = ('user', 'question')
		ordering = ['-created_at']


class QuestionImpression(models.Model):
	question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='impressions')
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name='question_impressions',
	)
	shown_at = models.DateTimeField(auto_now_add=True)


class DailyQuestion(models.Model):
	day = models.DateField(unique=True)
	question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='daily_question_entries')
	created_at = models.DateTimeField(auto_now_add=True)
	archived_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		ordering = ['-day']
