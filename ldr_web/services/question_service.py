from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any, Iterable, Optional

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Max, Prefetch, Q
from django.utils import timezone

from ..models import DailyQuestion, Question, QuestionAnswer, QuestionCategory, QuestionImpression, QuestionLike, QuestionSource


@dataclass(frozen=True)
class QuestionCard:
    question: Question
    answer_count: int
    like_count: int
    is_liked: bool
    is_answered: bool
    last_shown_at: Optional[datetime]
    is_daily: bool
    status_key: str
    status_label: str
    status_badge: str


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
    def get_dashboard_context(cls, user: Any, category: str | None = None, limit: int = DEFAULT_LIMIT) -> dict:
        return cls.get_home_context(user=user, category=category, limit=limit)

    @classmethod
    def get_home_context(cls, user: Any, category: str | None = None, limit: int = DEFAULT_LIMIT) -> dict:
        service = cls()
        daily_question = service.get_or_select_daily_question()
        feed_items = service.build_feed(user=user, category=category, limit=limit)
        featured_question = next((item for item in feed_items if item.question.is_featured), None)
        remaining_items = [item for item in feed_items if not item.question.is_featured]
        pinned_questions = [item for item in remaining_items if item.question.is_pinned]
        regular_questions = [item for item in remaining_items if not item.question.is_pinned]
        streak = service.get_shared_streak()
        return {
            'daily_question': daily_question,
            'feed_items': feed_items,
            'featured_question': featured_question,
            'pinned_questions': pinned_questions,
            'priority_questions': regular_questions[:6],
            'regular_questions': regular_questions[6:],
            'streak': streak,
            'selected_category': category or '',
            'categories': QuestionCategory.choices,
        }

    @classmethod
    def get_manage_questions_context(cls, user: Any) -> dict:
        service = cls()
        visible_cards = service._build_question_cards(
            user=user,
            questions=list(service._question_queryset(include_hidden=False)),
        )
        hidden_cards = service._build_question_cards(
            user=user,
            questions=list(service._question_queryset(include_hidden=True).filter(is_hidden=True)),
        )
        featured_question = next((item for item in visible_cards if item.question.is_featured), None)
        pinned_questions = [item for item in visible_cards if item.question.is_pinned and not item.question.is_featured]
        regular_questions = [item for item in visible_cards if not item.question.is_pinned and not item.question.is_featured]
        return {
            'featured_question': featured_question,
            'pinned_questions': pinned_questions,
            'priority_questions': regular_questions[:8],
            'remaining_questions': regular_questions[8:],
            'hidden_questions': hidden_cards,
        }

    @classmethod
    def get_answer_history_context(
        cls,
        answer_filter: str = 'all',
        sort: str = 'newest',
        query: str = '',
    ) -> dict:
        service = cls()
        queryset = QuestionAnswer.objects.select_related('question', 'user')

        if answer_filter == 'ananya':
            queryset = queryset.filter(user__username__iexact='ananya')
        elif answer_filter == 'rishit':
            queryset = queryset.filter(user__username__iexact='rishit')

        if query:
            queryset = queryset.filter(Q(question__text__icontains=query) | Q(answer_text__icontains=query))

        queryset = queryset.order_by('-created_at' if sort != 'oldest' else 'created_at')
        answers = list(queryset)
        return {
            'answers': answers,
            'filter_value': answer_filter,
            'sort_value': sort,
            'search_value': query,
            'totals': {
                'all': QuestionAnswer.objects.count(),
                'ananya': QuestionAnswer.objects.filter(user__username__iexact='ananya').count(),
                'rishit': QuestionAnswer.objects.filter(user__username__iexact='rishit').count(),
            },
        }

    def build_feed(self, user: Any, category: str | None = None, limit: int = DEFAULT_LIMIT) -> list[QuestionCard]:
        questions = self._select_questions(category=category, limit=limit)
        self._record_impressions(user=user, questions=questions)
        return [self._to_feed_item(user=user, question=question) for question in questions]

    def _select_questions(self, category: str | None, limit: int) -> list[Question]:
        queryset = self._question_queryset(category=category, include_hidden=False)
        questions = list(queryset[:limit])
        if not questions:
            questions = list(self._question_queryset(category=category, include_hidden=False)[:limit])
        return questions

    def _question_queryset(self, category: str | None = None, include_hidden: bool = False):
        queryset = (
            Question.objects.select_related('created_by')
            .annotate(
                answer_count=Count('answers', distinct=True),
                like_count=Count('likes', distinct=True),
                last_shown_at=Max('impressions__shown_at'),
            )
            .prefetch_related(Prefetch('answers', queryset=QuestionAnswer.objects.select_related('user').order_by('created_at')))
            .order_by('-is_featured', '-is_pinned', '-priority_score', '-created_at', '-id')
        )
        if category:
            queryset = queryset.filter(category=category)
        if not include_hidden:
            queryset = queryset.filter(is_active=True, is_hidden=False)
        return queryset

    def _build_question_cards(self, user: Any, questions: list[Question]) -> list[QuestionCard]:
        return [self._to_feed_item(user=user, question=question) for question in questions]

    def _to_feed_item(self, user: Any, question: Question) -> QuestionCard:
        status = question.answer_state()
        return QuestionCard(
            question=question,
            answer_count=getattr(question, 'answer_count', 0),
            like_count=getattr(question, 'like_count', 0),
            is_liked=QuestionLike.objects.filter(user=user, question=question).exists(),
            is_answered=QuestionAnswer.objects.filter(user=user, question=question).exists(),
            last_shown_at=getattr(question, 'last_shown_at', None),
            is_daily=DailyQuestion.objects.filter(question=question, day=timezone.localdate()).exists(),
            status_key=status['key'],
            status_label=status['label'],
            status_badge=status['badge'],
        )

    def _record_impressions(self, user: Any, questions: Iterable[Question]) -> None:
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
                    'priority_score': 0,
                },
            )
            return question
        return None

    @transaction.atomic
    def submit_question(self, text: str, category: str, submitted_by: Any | None = None) -> Question:
        question, created = Question.objects.get_or_create(
            text=text.strip(),
            defaults={
                'category': category,
                'source': QuestionSource.USER_SUBMITTED,
                'created_by': submitted_by,
                'priority_score': self._next_priority_score(),
            },
        )
        if not created:
            update_fields = []
            if question.is_hidden:
                question.is_hidden = False
                update_fields.append('is_hidden')
            if question.category != category:
                question.category = category
                update_fields.append('category')
            if question.source != QuestionSource.USER_SUBMITTED:
                question.source = QuestionSource.USER_SUBMITTED
                update_fields.append('source')
            if submitted_by and question.created_by_id is None:
                question.created_by = submitted_by
                update_fields.append('created_by')
            if update_fields:
                question.save(update_fields=update_fields)
        return question

    @transaction.atomic
    def toggle_like(self, user: Any, question: Question) -> bool:
        like = QuestionLike.objects.filter(user=user, question=question).first()
        if like:
            like.delete()
            return False
        QuestionLike.objects.create(user=user, question=question)
        return True

    @transaction.atomic
    def answer_question(self, user: Any, question: Question, answer_text: str) -> QuestionAnswer:
        answer, _ = QuestionAnswer.objects.update_or_create(
            user=user,
            question=question,
            defaults={'answer_text': answer_text.strip()},
        )
        return answer

    @transaction.atomic
    def set_featured_question(self, question: Question) -> Question:
        Question.objects.exclude(pk=question.pk).filter(is_featured=True).update(is_featured=False)
        question.is_featured = True
        question.is_hidden = False
        question.save(update_fields=['is_featured', 'is_hidden'])
        return question

    @transaction.atomic
    def clear_featured_question(self, question: Question) -> Question:
        if question.is_featured:
            question.is_featured = False
            question.save(update_fields=['is_featured'])
        return question

    @transaction.atomic
    def set_pinned_state(self, question: Question, pinned: bool) -> Question:
        question.is_pinned = pinned
        if pinned:
            question.is_hidden = False
        question.save(update_fields=['is_pinned', 'is_hidden'])
        return question

    @transaction.atomic
    def set_hidden_state(self, question: Question, hidden: bool) -> Question:
        question.is_hidden = hidden
        if hidden:
            question.is_featured = False
            question.is_pinned = False
            question.save(update_fields=['is_hidden', 'is_featured', 'is_pinned'])
        else:
            question.save(update_fields=['is_hidden'])
        return question

    @transaction.atomic
    def move_question(self, question: Question, direction: str) -> Question:
        if question.is_featured or question.is_hidden:
            return question

        siblings = list(self._reorderable_siblings(question))
        index = next((position for position, sibling in enumerate(siblings) if sibling.pk == question.pk), -1)
        if index < 0:
            return question

        if direction == 'up' and index > 0:
            self._swap_priority_scores(question, siblings[index - 1])
        elif direction == 'down' and index < len(siblings) - 1:
            self._swap_priority_scores(question, siblings[index + 1])
        return question

    def _reorderable_siblings(self, question: Question):
        return (
            Question.objects.filter(
                is_active=True,
                is_hidden=False,
                is_featured=False,
                is_pinned=question.is_pinned,
            )
            .order_by('-priority_score', '-created_at', '-id')
        )

    def _swap_priority_scores(self, first: Question, second: Question) -> None:
        first_priority = first.priority_score
        second_priority = second.priority_score
        first.priority_score = second_priority
        second.priority_score = first_priority
        first.save(update_fields=['priority_score'])
        second.save(update_fields=['priority_score'])

    def _next_priority_score(self) -> int:
        highest_score = Question.objects.aggregate(max_score=Max('priority_score')).get('max_score') or 0
        return highest_score + 10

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
            Question.objects.filter(is_active=True, is_hidden=False)
            .annotate(answer_count=Count('answers', distinct=True))
            .order_by('answer_count', '-priority_score', '-created_at', '-id')
            .first()
        )
        if latest_question:
            return latest_question
        return Question.objects.create(
            text='What makes today feel worth remembering together?',
            category=QuestionCategory.RANDOM,
            source=QuestionSource.SYSTEM,
            priority_score=10,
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