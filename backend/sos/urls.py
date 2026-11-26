from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register('locais', views.LocalViewSet)
router.register('categorias', views.CategoriaViewSet)
router.register('status', views.StatusViewSet)
router.register('tecnicos', views.TecnicoViewSet, basename='tecnico')
router.register('ocorrencias', views.OcorrenciaViewSet, basename='ocorrencia')
router.register('notificacoes', views.NotificacaoViewSet, basename='notificacao')

urlpatterns = [
    path('auth/cadastro/', views.cadastro, name='cadastro'),
    path('auth/login/', views.login, name='login'),
    path('auth/logout/', views.logout, name='logout'),
    path('auth/eu/', views.eu, name='eu'),
    path('dashboard/', views.indicadores, name='dashboard'),
    path('', include(router.urls)),
]
