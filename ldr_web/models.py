from django.conf import settings
from django.db import models
from django.db.models import Q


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
	created_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name='created_questions',
	)
	priority_score = models.IntegerField(default=0, db_index=True)
	is_pinned = models.BooleanField(default=False, db_index=True)
	is_featured = models.BooleanField(default=False, db_index=True)
	is_hidden = models.BooleanField(default=False, db_index=True)
	created_at = models.DateTimeField(auto_now_add=True)
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ['-is_featured', '-is_pinned', '-priority_score', '-created_at', '-id']
		constraints = [
			models.UniqueConstraint(
				fields=['is_featured'],
				condition=Q(is_featured=True),
				name='single_featured_question',
			),
		]

	def __str__(self) -> str:
		return self.text[:80]

	def answer_state(self) -> dict[str, str]:
		answerers = {answer.user.username.lower() for answer in self.answers.select_related('user').all() if answer.user_id and answer.user}
		ananya_answered = 'ananya' in answerers
		rishit_answered = 'rishit' in answerers
		if ananya_answered and rishit_answered:
			return {'key': 'both', 'label': 'Answered By Both', 'badge': '💖 Answered By Both'}
		if ananya_answered:
			return {'key': 'ananya', 'label': 'Answered By Ananya', 'badge': '💌 Answered By Ananya'}
		if rishit_answered:
			return {'key': 'rishit', 'label': 'Answered By Rishit', 'badge': '💌 Answered By Rishit'}
		return {'key': 'unanswered', 'label': 'Unanswered', 'badge': '🕊️ Unanswered'}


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
	updated_at = models.DateTimeField(auto_now=True)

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


class BucketListItem(models.Model):
	text = models.CharField(max_length=200)
	created_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name='bucket_list_items',
	)
	is_completed = models.BooleanField(default=False, db_index=True)
	completed_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['is_completed', '-created_at', '-id']

	def __str__(self) -> str:
		return self.text[:80]
