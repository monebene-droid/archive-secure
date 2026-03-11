# archive/urls.py
# Routes de l'application

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Accueil
    path('', views.accueil, name='accueil'),
    
    # Authentification
    path('login/', auth_views.LoginView.as_view(template_name='archive/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Profil
    path('profil/', views.profil, name='profil'),
    
    # Gestion des documents
    path('documents/', views.liste_documents, name='liste_documents'),
    path('documents/upload/', views.upload_document, name='upload_document'),
    path('documents/<int:pk>/', views.detail_document, name='detail_document'),
    path('documents/<int:pk>/supprimer/', views.supprimer_document, name='supprimer_document'),
    path('documents/<int:pk>/verifier/', views.verifier_integrite, name='verifier_integrite'),
    path('documents/<int:pk>/telecharger/', views.telecharger_document, name='telecharger_document'),
    path('documents/<int:pk>/visualiser/', views.visualiser_document, name='visualiser_document'),
]