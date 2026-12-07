from celery import shared_task
from django.core.cache import cache

from .models import Profile
from .cache_keys import (
    BEST_MEMBERS_CACHE_KEY,
    SIDEBAR_CACHE_TIMEOUT,
)


@shared_task
def update_best_members_cache():

    best_members = list(
        Profile.objects.best_members(limit=10)
    )

    cache.set(
        BEST_MEMBERS_CACHE_KEY,
        best_members,
        timeout=SIDEBAR_CACHE_TIMEOUT
    )

    return len(best_members)