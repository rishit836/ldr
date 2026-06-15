from django.contrib import admin

from .models import BucketListItem, DailyQuestion, Question, QuestionAnswer, QuestionImpression, QuestionLike


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
	list_display = ('id', 'text', 'category', 'source', 'priority_score', 'is_pinned', 'is_featured', 'is_hidden', 'is_active', 'created_at')
	list_filter = ('category', 'source', 'is_pinned', 'is_featured', 'is_hidden', 'is_active', 'created_at')
	search_fields = ('text', 'created_by__username')


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
	list_display = ('id', 'user', 'question', 'created_at')
	search_fields = ('user__username', 'question__text')


@admin.register(QuestionAnswer)
class QuestionAnswerAdmin(admin.ModelAdmin):
	list_display = ('id', 'user', 'question', 'created_at', 'updated_at')
	search_fields = ('user__username', 'question__text', 'answer_text')


@admin.register(QuestionImpression)
class QuestionImpressionAdmin(admin.ModelAdmin):
	list_display = ('id', 'question', 'user', 'shown_at')
	search_fields = ('question__text', 'user__username')


@admin.register(DailyQuestion)
class DailyQuestionAdmin(admin.ModelAdmin):
	list_display = ('day', 'question', 'created_at', 'archived_at')
	list_filter = ('day', 'created_at')


@admin.register(BucketListItem)
class BucketListItemAdmin(admin.ModelAdmin):
	list_display = ('id', 'text', 'created_by', 'is_completed', 'created_at', 'completed_at')
	list_filter = ('is_completed', 'created_at', 'completed_at')
	search_fields = ('text', 'created_by__username')
