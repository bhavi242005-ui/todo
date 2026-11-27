from django.urls import path

from . import views

urlpatterns = [
    # pages
    path('', views.home, name='home'),
    path('complete/', views.complete, name='complete'),
    path('trash/', views.trash, name='trash'),
    path('about/', views.about, name='about'),

    # create / edit
    path('add/', views.add, name='add'),
    path('update/<int:pk>/', views.update, name='update'),

    # status changes (POST)
    path('acomplete/<int:pk>/', views.acomplete, name='acomplete'),  # active    -> completed
    path('adelete/<int:pk>/', views.adelete, name='adelete'),        # active    -> trash
    path('crestore/<int:pk>/', views.crestore, name='crestore'),     # completed -> active
    path('cdelete/<int:pk>/', views.cdelete, name='cdelete'),        # completed -> trash
    path('trestore/<int:pk>/', views.trestore, name='trestore'),     # trash     -> active

    # permanent deletion (POST)
    path('tdelete/<int:pk>/', views.tdelete, name='tdelete'),
    path('tdelete_all/', views.tdelete_all, name='tdelete_all'),
]
