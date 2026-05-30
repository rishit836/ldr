from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Iterable, Optional

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Max
from django.utils import timezone

from ..models import DailyQuestion, Question, QuestionAnswer, QuestionCategory, QuestionImpression, QuestionLike, QuestionSource

User = get_user_model()


@dataclass(frozen=True)
class FeedItem:
    question: Question
    answer_count: int
    like_count: int
    is_liked: bool
    is_answered: bool
    last_shown_at: Optional[datetime]
    is_daily: bool


class LLMQuestionProvider:
    """Future integration point for OpenAI, Gemini, or similar providers."""

    def generate_question(self, category: str | None = None) -> str | None:
        if not getattr(settings, 'QUESTION_AI_ENABLED', False):
            return None
        return None


class QuestionService:
    RECENT_WINDOW_DAYS = 14
    DEFAULT_LIMIT = 20

    def __init__(self) -> None:
        self.ai_provider = LLMQuestionProvider()

    @classmethod
    def get_dashboard_context(cls, user: User, category: str | None = None, limit: int = DEFAULT_LIMIT) -> dict:
        service = cls()
        daily_question = service.get_or_select_daily_question()
        feed_items = service.build_feed(user=user, category=category, limit=limit)
        streak = service.get_shared_streak()
        return {
            'daily_question': daily_question,
            'feed_items': feed_items,
            'streak': streak,
            'selected_category': category or '',
            'categories': QuestionCategory.choices,
        }

    def build_feed(self, user: User, category: str | None = None, limit: int = DEFAULT_LIMIT) -> list[FeedItem]:
        questions = self._select_questions(category=category, limit=limit)
        self._record_impressions(user=user, questions=questions)
        return [self._to_feed_item(user=user, question=question) for question in questions]

    def _select_questions(self, category: str | None, limit: int) -> list[Question]:
        cutoff = timezone.now() - timedelta(days=self.RECENT_WINDOW_DAYS)
        recent_question_ids = list(
            QuestionImpression.objects.filter(shown_at__gte=cutoff)
            .values_list('question_id', flat=True)
            .distinct()
        )
        queryset = (
            Question.objects.filter(is_active=True)
            .annotate(
                answer_count=Count('answers', distinct=True),
                like_count=Count('likes', distinct=True),
                last_shown_at=Max('impressions__shown_at'),
            )
        )
        if category:
            queryset = queryset.filter(category=category)
        queryset = queryset.exclude(id__in=recent_question_ids)

        candidates = list(queryset)
        if not candidates:
            candidates = list(Question.objects.filter(is_active=True))
            if category:
                candidates = [question for question in candidates if question.category == category]

        buckets: dict[str, list[Question]] = defaultdict(list)
        for question in candidates:
            buckets[question.category].append(question)

        epoch = timezone.make_aware(datetime(1970, 1, 1), dt_timezone.utc)
        for question_list in buckets.values():
            random.shuffle(question_list)
            question_list.sort(
                key=lambda question: (
                    getattr(question, 'answer_count', 0),
                    getattr(question, 'like_count', 0),
                    getattr(question, 'last_shown_at', None) or epoch,
                )
            )

        category_order = sorted(
            buckets.keys(),
            key=lambda bucket_category: (
                len(buckets[bucket_category]),
                random.random(),
            ),
        )

        selected: list[Question] = []
        while len(selected) < limit and any(buckets.values()):
            for bucket_category in list(category_order):
                if buckets[bucket_category]:
                    selected.append(buckets[bucket_category].pop(0))
                    if len(selected) >= limit:
                        break
            random.shuffle(category_order)
        return selected

    def _to_feed_item(self, user: User, question: Question) -> FeedItem:
        question = (
            Question.objects.filter(pk=question.pk)
            .annotate(
                answer_count=Count('answers', distinct=True),
                like_count=Count('likes', distinct=True),
                last_shown_at=Max('impressions__shown_at'),
            )
            .first()
        ) or question
        return FeedItem(
            question=question,
            answer_count=getattr(question, 'answer_count', 0),
            like_count=getattr(question, 'like_count', 0),
            is_liked=QuestionLike.objects.filter(user=user, question=question).exists(),
            is_answered=QuestionAnswer.objects.filter(user=user, question=question).exists(),
            last_shown_at=getattr(question, 'last_shown_at', None),
            is_daily=DailyQuestion.objects.filter(question=question, day=timezone.localdate()).exists(),
        )

    def _record_impressions(self, user: User, questions: Iterable[Question]) -> None:
        now = timezone.now()
        QuestionImpression.objects.bulk_create(
            [QuestionImpression(question=question, user=user, shown_at=now) for question in questions]
        )

    def generate_question(self, category: str | None = None) -> Question | None:
        generated_text = self.ai_provider.generate_question(category=category)
        if generated_text:
            question, _ = Question.objects.get_or_create(
                text=generated_text.strip(),
                defaults={
                    'category': category or QuestionCategory.RANDOM,
                    'source': QuestionSource.AI_GENERATED,
                },
            )
            return question
        return None

    @transaction.atomic
    def submit_question(self, text: str, category: str, submitted_by: User | None = None) -> Question:
        question, created = Question.objects.get_or_create(
            text=text.strip(),
            defaults={
                'category': category,
                'source': QuestionSource.USER_SUBMITTED,
                'submitted_by': submitted_by,
            },
        )
        if not created and not question.is_active:
            question.is_active = True
            question.category = category
            question.source = QuestionSource.USER_SUBMITTED
            if submitted_by and question.submitted_by_id is None:
                question.submitted_by = submitted_by
            question.save(update_fields=['is_active', 'category', 'source', 'submitted_by'])
        return question

    @transaction.atomic
    def toggle_like(self, user: User, question: Question) -> bool:
        like = QuestionLike.objects.filter(user=user, question=question).first()
        if like:
            like.delete()
            return False
        QuestionLike.objects.create(user=user, question=question)
        return True

    @transaction.atomic
    def answer_question(self, user: User, question: Question, answer_text: str) -> QuestionAnswer:
        answer, _ = QuestionAnswer.objects.update_or_create(
            user=user,
            question=question,
            defaults={'answer_text': answer_text.strip()},
        )
        return answer

    @transaction.atomic
    def get_or_select_daily_question(self) -> DailyQuestion:
        today = timezone.localdate()
        daily_question, created = DailyQuestion.objects.get_or_create(
            day=today,
            defaults={'question': self._pick_daily_question()},
        )
        if created:
            DailyQuestion.objects.filter(day__lt=today, archived_at__isnull=True).update(archived_at=timezone.now())
        return daily_question

    def _pick_daily_question(self) -> Question:
        generated = self.generate_question()
        if generated:
            return generated
        latest_question = (
            Question.objects.filter(is_active=True)
            .annotate(answer_count=Count('answers', distinct=True))
            .order_by('answer_count', '?')
            .first()
        )
        if latest_question:
            return latest_question
        return Question.objects.create(
            text='What makes today feel worth remembering together?',
            category=QuestionCategory.RANDOM,
            source=QuestionSource.SYSTEM,
        )

    def get_shared_streak(self) -> dict:
        answer_days = sorted(set(QuestionAnswer.objects.dates('created_at', 'day', order='ASC')))
        if not answer_days:
            return {'current_streak': 0, 'longest_streak': 0, 'last_answered_day': None}

        longest_streak = 1
        streak = 1
        previous_day = answer_days[0]
        for day in answer_days[1:]:
            if (day - previous_day).days == 1:
                streak += 1
            else:
                longest_streak = max(longest_streak, streak)
                streak = 1
            previous_day = day
        longest_streak = max(longest_streak, streak)

        today = timezone.localdate()
        current_streak = 0
        expected_day = today
        answer_day_set = set(answer_days)
        while expected_day in answer_day_set:
            current_streak += 1
            expected_day = expected_day - timedelta(days=1)

        return {
            'current_streak': current_streak,
            'longest_streak': longest_streak,
            'last_answered_day': answer_days[-1],
        }