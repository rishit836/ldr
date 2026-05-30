from django.db import migrations


def forwards(apps, schema_editor):
    Question = apps.get_model('ldr_web', 'Question')
    questions = list(Question.objects.order_by('created_at', 'id'))
    for index, question in enumerate(questions, start=1):
        question.priority_score = index * 10
    Question.objects.bulk_update(questions, ['priority_score'])


def backwards(apps, schema_editor):
    Question = apps.get_model('ldr_web', 'Question')
    Question.objects.all().update(priority_score=0)


class Migration(migrations.Migration):

    dependencies = [
        ('ldr_web', '0002_question_priority_feature_hide_and_answer_timestamp'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
