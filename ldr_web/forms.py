from django import forms

from .models import QuestionCategory


class QuestionAnswerForm(forms.Form):
    question_id = forms.IntegerField(widget=forms.HiddenInput)
    answer_text = forms.CharField(
        label='Your answer',
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write your answer...'}),
        max_length=2000,
    )


class QuestionSubmissionForm(forms.Form):
    text = forms.CharField(
        label='Question',
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Share a fresh relationship question...'}),
        max_length=2000,
    )
    category = forms.ChoiceField(choices=QuestionCategory.choices)