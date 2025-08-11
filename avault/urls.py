from django.urls import path
from . import views

app_name = 'avault'

urlpatterns = [
    path('', views.issue_list, name='issue_list'),
    path('issue/<int:pk>/', views.issue_detail, name='issue_detail'),
    path('issue/new/', views.issue_new, name='issue_new'),
    path('issue/<int:parent_id>/new/', views.issue_new, name='issue_new_subtask'),
    path('issue/<int:pk>/edit/', views.issue_edit, name='issue_edit'),
    path('issue/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('comment/<int:pk>/edit/', views.edit_comment, name='edit_comment'),
    path('issue/<int:pk>/assign/', views.quick_assign, name='quick_assign'),
    path('milestones/', views.milestone_list, name='milestone_list'),
    path('milestone/<int:pk>/', views.milestone_detail, name='milestone_detail'),
    path('milestone/new/', views.milestone_new, name='milestone_new'),
    path('milestone/<int:pk>/edit/', views.milestone_edit, name='milestone_edit'),
    path('milestone/<int:milestone_pk>/release/new/', views.release_new, name='release_new'),
    path('release/<int:pk>/', views.release_detail, name='release_detail'),
    path('release/<int:pk>/edit/', views.release_edit, name='release_edit'),
]
