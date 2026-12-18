from django.urls import path

from . import views

urlpatterns = [
    path('skills/', views.SkillListCreateView.as_view(), name='practice-skills'),
    path('professions/', views.ProfessionListCreateView.as_view(), name='practice-professions'),
    path('professions/<int:pk>/', views.ProfessionDetailView.as_view(), name='practice-profession'),
    path('warriors/', views.WarriorListCreateView.as_view(), name='practice-warriors'),
    path('warriors/professions/', views.WarriorProfessionsView.as_view(), name='practice-warrior-professions'),
    path('warriors/skills/', views.WarriorSkillsView.as_view(), name='practice-warrior-skills'),
    path('warriors/<int:pk>/', views.WarriorDetailView.as_view(), name='practice-warrior'),
    path('skill-levels/', views.SkillLevelListCreateView.as_view(), name='practice-skill-levels'),
    path('skill-levels/<int:pk>/', views.SkillLevelDetailView.as_view(), name='practice-skill-level'),
]
