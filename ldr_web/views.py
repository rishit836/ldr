from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import BucketListItemForm, QuestionAnswerForm, QuestionSubmissionForm
from .models import BucketListItem, Question
from .services.question_service import QuestionService


class RelationshipLoginView(LoginView):
    template_name = 'ldr_web/login.html'
    redirect_authenticated_user = True


class RelationshipLogoutView(LogoutView):
    next_page = 'login'


@login_required
def home(request: HttpRequest) -> HttpResponse:
    category = request.GET.get('category') or None
    dashboard = QuestionService.get_home_context(request.user, category=category)
    dashboard['answer_form'] = QuestionAnswerForm()
    dashboard['submission_form'] = QuestionSubmissionForm()
    dashboard['bucket_list_form'] = BucketListItemForm()
    dashboard['bucket_list_items'] = BucketListItem.objects.select_related('created_by').all()
    dashboard['show_answer_saved_popup'] = request.session.pop('show_answer_saved_popup', False)
    dashboard['saved_question_text'] = request.session.pop('saved_question_text', '')
    return render(request, 'ldr_web/home.html', dashboard)


@login_required
def answer_history(request: HttpRequest) -> HttpResponse:
    history = QuestionService.get_answer_history_context(
        answer_filter=request.GET.get('filter', 'all'),
        sort=request.GET.get('sort', 'newest'),
        query=request.GET.get('q', '').strip(),
    )
    return render(request, 'ldr_web/answer_history.html', history)


@login_required
def manage_questions(request: HttpRequest) -> HttpResponse:
    context = QuestionService.get_manage_questions_context(request.user)
    return render(request, 'ldr_web/manage_questions.html', context)


@require_POST
@login_required
def question_action(request: HttpRequest, question_id: int) -> HttpResponse:
    question = get_object_or_404(Question, pk=question_id, is_active=True, is_hidden=False)
    service = QuestionService()
    action = request.POST.get('action')
    if action == 'like':
        liked = service.toggle_like(request.user, question)
        messages.success(request, 'Saved to shared favorites.' if liked else 'Removed from shared favorites.')
    elif action == 'answer':
        form = QuestionAnswerForm(request.POST)
        if form.is_valid():
            service.answer_question(request.user, question, form.cleaned_data['answer_text'])
            request.session['show_answer_saved_popup'] = True
            request.session['saved_question_text'] = question.text
            messages.success(request, 'Answer saved for both of you.')
        else:
            messages.error(request, 'Please add an answer before saving.')
    return redirect('home')


@require_POST
@login_required
def manage_question_action(request: HttpRequest, question_id: int) -> HttpResponse:
    question = get_object_or_404(Question, pk=question_id)
    service = QuestionService()
    action = request.POST.get('action')

    if action == 'move_up':
        service.move_question(question, 'up')
        messages.success(request, 'Question moved up.')
    elif action == 'move_down':
        service.move_question(question, 'down')
        messages.success(request, 'Question moved down.')
    elif action == 'pin':
        service.set_pinned_state(question, True)
        messages.success(request, 'Question pinned.')
    elif action == 'unpin':
        service.set_pinned_state(question, False)
        messages.success(request, 'Question unpinned.')
    elif action == 'hide':
        service.set_hidden_state(question, True)
        messages.success(request, 'Question hidden from the homepage.')
    elif action == 'restore':
        service.set_hidden_state(question, False)
        messages.success(request, 'Question restored.')
    elif action == 'feature':
        service.set_featured_question(question)
        messages.success(request, 'Featured question updated.')
    elif action == 'unfeature':
        service.clear_featured_question(question)
        messages.success(request, 'Featured question removed.')
    return redirect('manage_questions')


@require_POST
@login_required
def add_bucket_list_item(request: HttpRequest) -> HttpResponse:
    form = BucketListItemForm(request.POST)
    if form.is_valid():
        BucketListItem.objects.create(text=form.cleaned_data['text'].strip(), created_by=request.user)
        messages.success(request, 'Added to our bucket list.')
    else:
        messages.error(request, 'Please write a bucket list item first.')
    return redirect('home')


@require_POST
@login_required
def toggle_bucket_list_item(request: HttpRequest, item_id: int) -> HttpResponse:
    item = get_object_or_404(BucketListItem, pk=item_id)
    item.is_completed = not item.is_completed
    item.completed_at = timezone.now() if item.is_completed else None
    item.save(update_fields=['is_completed', 'completed_at'])
    messages.success(request, 'Bucket list updated.')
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
