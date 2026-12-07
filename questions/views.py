import time

import jwt

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, HttpResponseServerError, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST, require_GET

from .models import Question, Tag
from .forms import QuestionForm, AnswerForm
from .utils import paginate
from .tasks import (
    publish_new_answer,
    send_new_answer_email,
)


ANSWERS_PER_PAGE = 10


def index(request):

    search_text = request.GET.get('q', '').strip()

    if search_text:
        questions_queryset = (
            Question.objects.search(search_text)
            if len(search_text) >= 2
            else Question.objects.none()
        )
    else:
        questions_queryset = Question.objects.new()

    page_obj = paginate(questions_queryset, request)

    return render(request, 'questions/index.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_text,
    })

@require_GET
def search_suggestions(request):

    search_text = request.GET.get('q', '').strip()

    if len(search_text) < 2:
        return JsonResponse({
            'results': []
        })

    questions = Question.objects.search(search_text)[:8]

    results = []

    for question in questions:

        preview = ' '.join(question.text.split())

        if len(preview) > 140:
            preview = preview[:137] + '...'

        results.append({
            'id': question.pk,
            'title': question.title,
            'preview': preview,
            'url': question.get_absolute_url(),
        })

    return JsonResponse({
        'results': results
    })


def hot(request):
    page_obj = paginate(Question.objects.best(), request)

    return render(request, 'questions/hot.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
    })


def tag(request, tag_name):
    current_tag = get_object_or_404(Tag, slug=tag_name)
    page_obj = paginate(Question.objects.by_tag(tag_name), request)

    return render(request, 'questions/tag.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
        'tag_name': current_tag.name,
    })


def _render_question_detail(request, question_item, answer_form=None):
    answers_page = paginate(
        question_item.answers.with_related(),
        request,
        per_page=ANSWERS_PER_PAGE
    )

    if answer_form is None:
        answer_form = AnswerForm()

    return render(request, 'questions/question.html', {
        'question_item': question_item,
        'answers': answers_page.object_list,
        'answers_page_obj': answers_page,
        'answer_form': answer_form,

        'centrifugo_ws_url': settings.CENTRIFUGO_WS_URL,
    })


def detail(request, question_id):
    question_item = get_object_or_404(
        Question.objects.with_related(),
        pk=question_id
    )

    return _render_question_detail(request, question_item)


@require_GET
def centrifugo_connection_token(request):

    secret = settings.CENTRIFUGO_TOKEN_HMAC_SECRET_KEY

    if not secret:
        return HttpResponseServerError(
            'Centrifugo token secret is not configured'
        )

    if request.user.is_authenticated:
        user_id = str(request.user.pk)
    else:
        user_id = ''

    payload = {
        'sub': user_id,
        'exp': int(time.time()) + 3600,
    }

    token = jwt.encode(
        payload,
        secret,
        algorithm='HS256'
    )

    return HttpResponse(
        token,
        content_type='text/plain'
    )


@login_required
def ask(request):
    if request.method == 'POST':
        form = QuestionForm(request.POST)

        if form.is_valid():
            question = form.save(author=request.user)
            return redirect(question.get_absolute_url())

    else:
        form = QuestionForm()

    return render(request, 'questions/ask.html', {
        'form': form,
    })


@login_required
@require_POST
def create_answer(request, question_id):
    question_item = get_object_or_404(
        Question,
        pk=question_id
    )

    form = AnswerForm(request.POST)

    if form.is_valid():
        answer = form.save(
            author=request.user,
            question=question_item
        )

        answer_id = answer.pk

        transaction.on_commit(
            lambda: publish_new_answer.delay(answer_id)
        )

        transaction.on_commit(
            lambda: send_new_answer_email.delay(answer_id)
        )

        answers_count = question_item.answers.count()

        page_number = (
            (answers_count - 1) // ANSWERS_PER_PAGE
        ) + 1

        return redirect(
            f'{question_item.get_absolute_url()}'
            f'?page={page_number}#answer-{answer.pk}'
        )

    return _render_question_detail(
        request,
        question_item,
        answer_form=form
    )