"""
URLs do projeto.

/api/    API REST (Django REST Framework), consumida pelo frontend em React
/admin/  administrador do Django
/media/  fotos enviadas pelos usuários

Em produção, as demais rotas devolvem o index.html do build do React
(frontend/dist), que cuida da navegação entre as telas.
"""

from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path, re_path
from django.views.static import serve


def frontend(request):
    index = settings.FRONTEND_DIST / 'index.html'
    if not index.exists():
        raise Http404('Build do frontend não encontrado. Rode npm run build na pasta frontend.')
    return FileResponse(open(index, 'rb'), content_type='text/html')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('sos.urls')),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^(?!api/|admin/|media/|static/).*$', frontend),
]
