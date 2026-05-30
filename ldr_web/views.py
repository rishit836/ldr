from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import QuestionAnswerForm, QuestionSubmissionForm
from .models import Question
from .services.question_service import QuestionService


class RelationshipLoginView(LoginView):
    template_name = 'ldr_web/login.html'
    redirect_authenticated_user = True


class RelationshipLogoutView(LogoutView):
    next_page = 'login'


@login_required
def home(request: HttpRequest) -> HttpResponse:
    category = request.GET.get('category') or None
    dashboard = QuestionService.get_dashboard_context(request.user, category=category)
    dashboard['answer_form'] = QuestionAnswerForm()
    dashboard['submission_form'] = QuestionSubmissionForm()
    return render(request, 'ldr_web/home.html', dashboard)


@require_POST
@login_required
def question_action(request: HttpRequest, question_id: int) -> HttpResponse:
    question = get_object_or_404(Question, pk=question_id, is_active=True)
    service = QuestionService()
    action = request.POST.get('action')
    if action == 'like':
        liked = service.toggle_like(request.user, question)
        messages.success(request, 'Saved to shared favorites.' if liked else 'Removed from shared favorites.')
    elif action == 'answer':
        form = QuestionAnswerForm(request.POST)
        if form.is_valid():
            service.answer_question(request.user, question, form.cleaned_data['answer_text'])
            messages.success(request, 'Answer saved for both of you.')
        else:
            messages.error(request, 'Please add an answer before saving.')
    return redirect('home')


def submit_question(request: HttpRequest) -> HttpResponse:
    service = QuestionService()
    if request.method == 'POST':
        form = QuestionSubmissionForm(request.POST)
        if form.is_valid():
            service.submit_question(
                text=form.cleaned_data['text'],
                category=form.cleaned_data['category'],
                submitted_by=request.user if request.user.is_authenticated else None,
            )
            messages.success(request, 'Question added to the shared collection.')
            return redirect('home')
    else:
        form = QuestionSubmissionForm()
    return render(request, 'ldr_web/submit_question.html', {'form': form})
