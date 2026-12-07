from django.urls import path
from . import views

urlpatterns = [
    path(
        'search/suggestions/',
        views.search_suggestions,
        name='search_suggestions'
    ),

    path(
        'centrifugo/connection_token/',
        views.centrifugo_connection_token,
        name='centrifugo_connection_token'
    ),

    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('tag/<str:tag_name>/', views.tag, name='tag'),

    path(
        'question/<int:question_id>/answer/',
        views.create_answer,
        name='answer_create'
    ),

    path(
        'question/<int:question_id>/',
        views.detail,
        name='question'
    ),

    path('ask/', views.ask, name='ask'),
]