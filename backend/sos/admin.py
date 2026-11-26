from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Alocacao, Categoria, FotoResolucao, Local, Notificacao, Ocorrencia, Status, Usuario,
)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Admin do usuário com login por e-mail. É por aqui que se criam as contas da
    Administração, que não podem ser criadas pelo cadastro público (CAD001)."""

    ordering = ['nome']
    list_display = ['nome', 'email', 'perfil', 'is_active']
    list_filter = ['perfil', 'is_active']
    search_fields = ['nome', 'email']
    fieldsets = [
        (None, {'fields': ['email', 'password']}),
        ('Dados', {'fields': ['nome', 'perfil']}),
        ('Permissões', {'fields': ['is_active', 'is_staff', 'is_superuser']}),
        ('Datas', {'fields': ['last_login', 'date_joined']}),
    ]
    add_fieldsets = [
        (None, {
            'classes': ['wide'],
            'fields': ['email', 'nome', 'perfil', 'password1', 'password2'],
        }),
    ]


class AlocacaoInline(admin.TabularInline):
    model = Alocacao
    extra = 0


class FotoResolucaoInline(admin.TabularInline):
    model = FotoResolucao
    extra = 0


@admin.register(Ocorrencia)
class OcorrenciaAdmin(admin.ModelAdmin):
    list_display = ['protocolo', 'local', 'categoria', 'status', 'relator', 'data_abertura']
    list_filter = ['status', 'categoria', 'local']
    search_fields = ['protocolo', 'descricao']
    inlines = [AlocacaoInline, FotoResolucaoInline]


admin.site.register([Local, Categoria, Status, Notificacao])
