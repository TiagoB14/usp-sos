"""Permissões por perfil de usuário."""

from rest_framework.permissions import BasePermission

from .models import Usuario


class _PerfilPermission(BasePermission):
    perfil = None
    message = 'Seu perfil não tem acesso a esta funcionalidade.'

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.perfil == self.perfil)


class IsRelator(_PerfilPermission):
    perfil = Usuario.Perfil.RELATOR


class IsTecnico(_PerfilPermission):
    perfil = Usuario.Perfil.TECNICO


class IsAdministracao(_PerfilPermission):
    perfil = Usuario.Perfil.ADMINISTRACAO
