"""
Configurações do projeto uspsos (backend do USP SOS, PMR3304).

O backend é uma API REST (Django REST Framework): ele só fornece dados em JSON.
A interface é o frontend em React, na pasta ../frontend.
"""

import os
from pathlib import Path

# Caminho base do backend: BASE_DIR / 'subpasta'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Build do frontend (npm run build), servido pelo Django em produção.
FRONTEND_DIST = BASE_DIR.parent / 'frontend' / 'dist'


# Em produção (Render) a chave vem da variável de ambiente SECRET_KEY;
# o valor abaixo é usado apenas em desenvolvimento.
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-usp-sos-desenvolvimento-troque-em-producao',
)

# O Render define a variável RENDER automaticamente; fora dele, modo debug.
DEBUG = 'RENDER' not in os.environ

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS = ['https://' + RENDER_EXTERNAL_HOSTNAME]
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')


# Aplicações

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'sos',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'uspsos.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'uspsos.wsgi.application'


# Banco de dados

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Usuário próprio: login por e-mail e campo perfil (Relator, Técnico, Administração).
AUTH_USER_MODEL = 'sos.Usuario'


# Validação de senhas

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Django REST Framework: autenticação por token e acesso só para usuários logados,
# exceto nas views que liberam o acesso anônimo (dashboard público, login, cadastro).

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}


# CORS: só é preciso quando o frontend roda em outro endereço (ex.: Render Static Site).
# Em desenvolvimento o Vite repassa /api para o Django, então não há chamada cruzada.
CORS_ALLOWED_ORIGINS = [
    origem for origem in os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',') if origem
]


# Internacionalização

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Sao_Paulo'

USE_I18N = True

USE_TZ = True


# Arquivos estáticos: os do Django (admin) e o build do frontend.

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.exists() else []

# Fotos enviadas pelos usuários (ocorrências e resoluções).
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Limite das fotos: 5 MB (caso de uso OCO001).
TAMANHO_MAXIMO_FOTO = 5 * 1024 * 1024

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
