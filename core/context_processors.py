from django.core.cache import cache

from questions.models import Tag
from core.models import Profile

from core.cache_keys import (
    POPULAR_TAGS_CACHE_KEY,
    BEST_MEMBERS_CACHE_KEY,
    SIDEBAR_CACHE_TIMEOUT,
)


def sidebar_data(request):

    popular_tags = cache.get(
        POPULAR_TAGS_CACHE_KEY
    )

    if popular_tags is None:
        popular_tags = list(
            Tag.objects.popular(limit=10)
        )

        cache.set(
            POPULAR_TAGS_CACHE_KEY,
            popular_tags,
            timeout=SIDEBAR_CACHE_TIMEOUT
        )

    best_members = cache.get(
        BEST_MEMBERS_CACHE_KEY
    )

    if best_members is None:
        best_members = list(
            Profile.objects.best_members(limit=10)
        )

        cache.set(
            BEST_MEMBERS_CACHE_KEY,
            best_members,
            timeout=SIDEBAR_CACHE_TIMEOUT
        )

    return {
        'popular_tags': popular_tags,
        'best_members': best_members,
    }