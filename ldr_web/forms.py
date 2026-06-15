from django import forms

from .models import QuestionCategory


class QuestionAnswerForm(forms.Form):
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


class BucketListItemForm(forms.Form):
    text = forms.CharField(
        label='',
        widget=forms.TextInput(attrs={'placeholder': 'Add a thing for us to do...'}),
        max_length=200,
    )
