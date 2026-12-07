import requests

from smtplib import SMTPException

from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail

from .models import Tag, Answer

from core.cache_keys import (
    POPULAR_TAGS_CACHE_KEY,
    SIDEBAR_CACHE_TIMEOUT,
)


@shared_task
def update_popular_tags_cache():

    popular_tags = list(
        Tag.objects.popular(limit=10)
    )

    cache.set(
        POPULAR_TAGS_CACHE_KEY,
        popular_tags,
        timeout=SIDEBAR_CACHE_TIMEOUT
    )

    return len(popular_tags)


@shared_task(
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    retry_kwargs={'max_retries': 5},
)
def publish_new_answer(answer_id):

    answer = Answer.objects.select_related(
        'author'
    ).get(pk=answer_id)

    channel = f'question:{answer.question_id}'

    publish_url = (
        f"{settings.CENTRIFUGO_API_URL.rstrip('/')}/publish"
    )

    payload = {
        'channel': channel,
        'data': {
            'type': 'new_answer',
            'question_id': answer.question_id,
            'answer': {
                'id': answer.pk,
                'text': answer.text,
                'author': answer.author.username,
            }
        }
    }

    response = requests.post(
        publish_url,
        headers={
            'X-API-Key': settings.CENTRIFUGO_API_KEY,
            'Content-Type': 'application/json',
        },
        json=payload,
        timeout=5
    )

    response.raise_for_status()

    result = response.json()

    if result.get('error'):
        raise RuntimeError(
            f'Centrifugo API error: {result["error"]}'
        )

    return {
        'answer_id': answer.pk,
        'channel': channel,
        'published': True,
    }


@shared_task(
    autoretry_for=(SMTPException, OSError),
    retry_backoff=True,
    retry_kwargs={'max_retries': 5},
)
def send_new_answer_email(answer_id):

    answer = Answer.objects.select_related(
        'author',
        'question__author'
    ).get(pk=answer_id)

    question = answer.question
    question_author = question.author

    recipient_email = question_author.email.strip()

    if not recipient_email:
        return {
            'sent': False,
            'reason': 'author_has_no_email',
            'answer_id': answer_id,
        }

    question_url = (
        f"{settings.SITE_URL.rstrip('/')}"
        f"{question.get_absolute_url()}"
    )

    subject = (
        f'Новый ответ на ваш вопрос: {question.title}'
    )

    message = (
        f'Здравствуйте, '
        f'{question_author.get_full_name() or question_author.username}!\n\n'

        f'На ваш вопрос поступил новый ответ.\n\n'

        f'Вопрос: {question.title}\n\n'

        f'Автор ответа: '
        f'{answer.author.get_full_name() or answer.author.username}\n\n'

        f'Текст ответа:\n'
        f'{answer.text}\n\n'

        f'Посмотреть вопрос:\n'
        f'{question_url}\n\n'

        f'С уважением,\n'
        f'Команда AskAnswer.'
    )

    sent = send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        using='default',
    )

    return {
        'sent': bool(sent),
        'recipient': recipient_email,
        'answer_id': answer_id,
    }