from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db.models import Max

from ldr_web.models import Question, QuestionCategory, QuestionSource
from ldr_web.services.question_service import QuestionService


class Command(BaseCommand):
    help = 'Seed the shared relationship question bank.'

    def handle(self, *args, **options):
        self._seed_questions()
        QuestionService().get_or_select_daily_question()
        self.stdout.write(self.style.SUCCESS('Question bank seeded.'))

    def _seed_questions(self) -> None:
        next_priority_score = (Question.objects.aggregate(max_score=Max('priority_score')).get('max_score') or 0) + 10
        for category, openers, contexts in self._question_blueprints():
            for opener in openers:
                for context in contexts:
                    question, created = Question.objects.get_or_create(
                        text=f'{opener} {context}?',
                        defaults={
                            'category': category,
                            'source': QuestionSource.SYSTEM,
                            'priority_score': next_priority_score,
                        },
                    )
                    if created:
                        next_priority_score += 10

    def _question_blueprints(self):
        return [
            (
                QuestionCategory.DEEP_CONVERSATIONS,
                [
                    'What feels hardest to say when',
                    'What do you wish was easier to share when',
                    'How do you usually protect your heart when',
                    'What makes you feel safest when',
                    'What would help you open up more when',
                    'What feeling shows up first when',
                    'What do you need most when',
                    'How do you want to be understood when',
                ],
                [
                    'the conversation gets vulnerable',
                    'you are both tired',
                    'something important is changing',
                    'a topic feels too big for text',
                    'the silence feels heavy',
                    'one of you needs reassurance',
                    'you are trying to explain a fear',
                    'you want to be fully honest',
                ],
            ),
            (
                QuestionCategory.RELATIONSHIP_GROWTH,
                [
                    'What habit would help your relationship grow if',
                    'How could you support each other better when',
                    'What small ritual would make love feel stronger when',
                    'What is one thing you could practice together when',
                    'What would growth look like if',
                    'What could you both do more intentionally when',
                    'How would you like to evolve as a pair when',
                    'What conversation would help you grow if',
                ],
                [
                    'you disagree about a plan',
                    'life gets busy',
                    'one of you needs extra support',
                    'you want to feel more connected',
                    'you are learning how to listen better',
                    'you want to repair after tension',
                    'you are making a big decision',
                    'you want to build trust over time',
                ],
            ),
            (
                QuestionCategory.FUTURE,
                [
                    'Where do you hope your story goes when',
                    'What future detail feels exciting when',
                    'How do you picture your life together when',
                    'What shared dream feels closest when',
                    'What would you love to create together when',
                    'What kind of future makes you feel calm when',
                    'How do you imagine supporting each other when',
                    'What does “we” look like when',
                ],
                [
                    'you think about the next year',
                    'you imagine a new home',
                    'you talk about routines',
                    'you plan something big',
                    'you imagine tougher seasons',
                    'you picture a celebration together',
                    'you talk about independence',
                    'you think about commitment',
                ],
            ),
            (
                QuestionCategory.CHILDHOOD,
                [
                    'What childhood memory still feels warm when',
                    'What part of your younger self still shows up when',
                    'What did home feel like when',
                    'What did you wish adults understood when',
                    'What small joy from childhood still matters when',
                    'What lesson from growing up still guides you when',
                    'What made you feel brave when',
                    'What memory do you rarely share when',
                ],
                [
                    'you think about family',
                    'you remember school days',
                    'you were learning to be independent',
                    'you wanted comfort',
                    'you needed encouragement',
                    'you were trying to be noticed',
                    'you felt different from others',
                    'you were dreaming big',
                ],
            ),
            (
                QuestionCategory.LOVE_LANGUAGE,
                [
                    'What makes affection feel real when',
                    'How do you know you are loved when',
                    'What is your favorite way to feel cared for when',
                    'What kind of attention feels the most meaningful when',
                    'What does love look like to you when',
                    'How do you most want to receive kindness when',
                    'What tiny gesture makes you melt when',
                    'What makes you feel appreciated when',
                ],
                [
                    'someone is busy but still tries',
                    'words are not enough',
                    'you are celebrating something small',
                    'you are having a hard day',
                    'you need comfort',
                    'you want to feel chosen',
                    'you are far apart',
                    'you are being supported quietly',
                ],
            ),
            (
                QuestionCategory.FEARS,
                [
                    'What fear gets smaller when',
                    'What makes you feel braver when',
                    'What worry do you hide most often when',
                    'What helps you calm down when',
                    'What is hardest to admit when',
                    'What fear do you want to outgrow when',
                    'What would make the unknown feel gentler when',
                    'What kind of reassurance helps most when',
                ],
                [
                    'things feel uncertain',
                    'you cannot control the outcome',
                    'you are afraid of disappointing someone',
                    'you are waiting for news',
                    'you feel misunderstood',
                    'you are stepping into change',
                    'you worry about distance',
                    'you need to trust the process',
                ],
            ),
            (
                QuestionCategory.DREAMS,
                [
                    'What dream still feels alive when',
                    'What would you chase if',
                    'What dream feels safest to say out loud when',
                    'What would you build together if',
                    'What future dream makes you smile when',
                    'What kind of life do you hope for when',
                    'What dream would you protect if',
                    'What would you love to celebrate if',
                ],
                [
                    'you imagine the next chapter',
                    'you feel bold',
                    'you have room to be playful',
                    'you think about possibility',
                    'you want something beautiful',
                    'you are planning ahead',
                    'you are allowed to start over',
                    'you are daydreaming together',
                ],
            ),
            (
                QuestionCategory.FUN_QUESTIONS,
                [
                    'What would make date night more fun when',
                    'What playful challenge would you both try when',
                    'What silly habit makes you laugh when',
                    'What would you choose for a spontaneous adventure when',
                    'What game would you invent if',
                    'What would make you both grin instantly when',
                    'What is your most unexpectedly funny trait when',
                    'What would you do first if',
                ],
                [
                    'you have a free afternoon',
                    'you want to break the routine',
                    'you are feeling playful',
                    'you need a shared laugh',
                    'you are planning a mini surprise',
                    'you have too much energy',
                    'you are pretending life is a movie',
                    'you can be a little ridiculous together',
                ],
            ),
            (
                QuestionCategory.RANDOM,
                [
                    'What detail about today would make you smile when',
                    'What question would you ask your future self when',
                    'What tiny thing has been on your mind when',
                    'What memory do you want to make next when',
                    'What would make this week feel lighter when',
                    'What is one surprise you would welcome when',
                    'What part of your day felt extra human when',
                    'What would you choose if',
                ],
                [
                    'you want to start over',
                    'you need a reset',
                    'you are being quietly reflective',
                    'you are looking for joy',
                    'you want something unexpected',
                    'you are making space for curiosity',
                    'you are craving simplicity',
                    'you are waiting for a sign',
                ],
            ),
        ]