"""Serializers: conversão entre os modelos e o JSON da API, com as validações."""

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import (
    Alocacao, Categoria, FotoResolucao, Local, Notificacao, Ocorrencia, Status, Usuario,
)


# ---------- Usuários e autenticação (CAD001, LOG001) ----------

class UsuarioSerializer(serializers.ModelSerializer):
    perfil_display = serializers.CharField(source='get_perfil_display', read_only=True)

    class Meta:
        model = Usuario
        fields = ['id', 'nome', 'email', 'perfil', 'perfil_display']


class CadastroSerializer(serializers.Serializer):
    """CAD001. Contas da Administração não podem ser criadas por aqui."""

    nome = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True, min_length=8)
    confirmacao_senha = serializers.CharField(write_only=True)
    perfil = serializers.ChoiceField(
        choices=[Usuario.Perfil.RELATOR, Usuario.Perfil.TECNICO]
    )

    def validate_email(self, email):
        email = email.lower()
        if not email.endswith('@usp.br'):
            raise serializers.ValidationError('Use o seu e-mail institucional (@usp.br).')
        if Usuario.objects.filter(email=email).exists():
            raise serializers.ValidationError('Este e-mail já está cadastrado.')
        return email

    def validate(self, dados):
        if dados['senha'] != dados['confirmacao_senha']:
            raise serializers.ValidationError({'confirmacao_senha': 'As senhas não coincidem.'})
        usuario = Usuario(nome=dados['nome'], email=dados['email'])
        try:
            validate_password(dados['senha'], usuario)
        except Exception as erro:  # ValidationError do Django
            raise serializers.ValidationError({'senha': list(erro.messages)})
        return dados

    def create(self, dados):
        return Usuario.objects.create_user(
            email=dados['email'], password=dados['senha'],
            nome=dados['nome'], perfil=dados['perfil'],
        )


class LoginSerializer(serializers.Serializer):
    """LOG001: valida e-mail e senha."""

    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True)

    def validate(self, dados):
        usuario = authenticate(
            self.context.get('request'), email=dados['email'].lower(), password=dados['senha']
        )
        if usuario is None:
            raise serializers.ValidationError('E-mail ou senha inválidos.')
        dados['usuario'] = usuario
        return dados


# ---------- Tabelas de apoio ----------

class LocalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Local
        fields = ['id', 'nome']


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nome', 'setor_responsavel']


class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Status
        fields = ['id', 'nome']


class TecnicoSerializer(serializers.ModelSerializer):
    """Técnico com a carga atual de chamados (OCO004)."""

    carga_atual = serializers.IntegerField(read_only=True)

    class Meta:
        model = Usuario
        fields = ['id', 'nome', 'email', 'carga_atual']


# ---------- Ocorrências ----------

class AlocacaoSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='tecnico.id', read_only=True)
    nome = serializers.CharField(source='tecnico.nome', read_only=True)

    class Meta:
        model = Alocacao
        fields = ['id', 'nome', 'data_alocacao']


class FotoResolucaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = FotoResolucao
        fields = ['id', 'arquivo']


class OcorrenciaSerializer(serializers.ModelSerializer):
    """Leitura de uma ocorrência (listas e detalhes)."""

    relator = serializers.CharField(source='relator.nome', read_only=True)
    local = LocalSerializer(read_only=True)
    categoria = CategoriaSerializer(read_only=True)
    status = serializers.CharField(source='status.nome', read_only=True)
    tecnicos = AlocacaoSerializer(source='alocacoes', many=True, read_only=True)
    tecnico_resolucao = serializers.CharField(
        source='tecnico_resolucao.nome', read_only=True, default=None
    )
    fotos_resolucao = FotoResolucaoSerializer(many=True, read_only=True)

    class Meta:
        model = Ocorrencia
        fields = [
            'id', 'protocolo', 'descricao', 'foto', 'data_abertura', 'data_fechamento',
            'relator', 'local', 'categoria', 'status', 'tecnicos', 'tecnico_resolucao',
            'relatorio_resolucao', 'justificativa_cancelamento', 'fotos_resolucao',
        ]


def validar_foto(foto):
    """Fotos: jpg ou png, até 5 MB (OCO001 e OCO005)."""
    if foto.size > settings.TAMANHO_MAXIMO_FOTO:
        raise serializers.ValidationError('A foto deve ter no máximo 5 MB.')
    if not foto.name.lower().endswith(('.jpg', '.jpeg', '.png')):
        raise serializers.ValidationError('A foto deve ser jpg ou png.')
    return foto


class OcorrenciaCriacaoSerializer(serializers.ModelSerializer):
    """OCO001: abertura de ocorrência pelo Relator."""

    local = serializers.PrimaryKeyRelatedField(queryset=Local.objects.all())
    categoria = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.all())
    foto = serializers.ImageField(required=False, validators=[validar_foto])

    class Meta:
        model = Ocorrencia
        fields = ['local', 'categoria', 'descricao', 'foto']


class AlteracaoStatusSerializer(serializers.Serializer):
    """OCO003: a Administração muda o status (triagem, andamento ou cancelamento)."""

    status = serializers.ChoiceField(
        choices=[Status.EM_TRIAGEM, Status.EM_ANDAMENTO, Status.CANCELADA]
    )
    justificativa = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, dados):
        if dados['status'] == Status.CANCELADA and not dados.get('justificativa', '').strip():
            raise serializers.ValidationError(
                {'justificativa': 'Informe a justificativa do cancelamento.'}
            )
        return dados


class AlocacaoEntradaSerializer(serializers.Serializer):
    """OCO004: um ou mais técnicos a alocar."""

    tecnicos = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.filter(perfil=Usuario.Perfil.TECNICO, is_active=True),
        many=True, allow_empty=False,
    )


class DesalocacaoSerializer(serializers.Serializer):
    tecnico = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.filter(perfil=Usuario.Perfil.TECNICO)
    )


class ResolucaoSerializer(serializers.Serializer):
    """OCO005: o técnico conclui o reparo ou marca a ocorrência como pendente."""

    RESOLVIDA = 'RESOLVIDA'
    PENDENTE = 'PENDENTE'

    resultado = serializers.ChoiceField(choices=[RESOLVIDA, PENDENTE])
    relatorio = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    motivo = serializers.CharField(max_length=200, required=False, allow_blank=True)
    fotos = serializers.ListField(
        child=serializers.ImageField(validators=[validar_foto]), required=False
    )

    def validate(self, dados):
        if dados['resultado'] == self.RESOLVIDA and not dados.get('relatorio', '').strip():
            raise serializers.ValidationError({'relatorio': 'Descreva o serviço realizado.'})
        if dados['resultado'] == self.PENDENTE and not dados.get('motivo', '').strip():
            raise serializers.ValidationError({'motivo': 'Informe o motivo da pendência.'})
        return dados


class NotificacaoSerializer(serializers.ModelSerializer):
    protocolo = serializers.CharField(source='ocorrencia.protocolo', read_only=True)
    ocorrencia = serializers.IntegerField(source='ocorrencia.id', read_only=True)

    class Meta:
        model = Notificacao
        fields = ['id', 'ocorrencia', 'protocolo', 'mensagem', 'data_hora']
