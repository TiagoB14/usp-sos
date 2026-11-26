"""Views da API. Cada view indica o caso de uso que atende."""

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import dashboard
from .models import (
    Alocacao, Categoria, FotoResolucao, Local, Notificacao, Ocorrencia, Status, Usuario,
)
from .permissions import IsAdministracao, IsRelator, IsTecnico
from .serializers import (
    AlocacaoEntradaSerializer, AlteracaoStatusSerializer, CadastroSerializer,
    CategoriaSerializer, DesalocacaoSerializer, LocalSerializer, LoginSerializer,
    NotificacaoSerializer, OcorrenciaCriacaoSerializer, OcorrenciaSerializer,
    ResolucaoSerializer, StatusSerializer, TecnicoSerializer, UsuarioSerializer,
)


# ---------- Autenticação ----------

@api_view(['POST'])
@permission_classes([AllowAny])
def cadastro(request):
    """CAD001 - Cadastro de Usuário."""
    serializer = CadastroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    usuario = serializer.save()
    return Response(UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """LOG001 - Login. Devolve o token que o frontend envia nas próximas requisições."""
    serializer = LoginSerializer(data=request.data, context={'request': request})
    serializer.is_valid(raise_exception=True)
    usuario = serializer.validated_data['usuario']
    token, _ = Token.objects.get_or_create(user=usuario)
    usuario.last_login = timezone.now()
    usuario.save(update_fields=['last_login'])
    return Response({'token': token.key, 'usuario': UsuarioSerializer(usuario).data})


@api_view(['POST'])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def eu(request):
    """Dados do usuário logado."""
    return Response(UsuarioSerializer(request.user).data)


# ---------- Tabelas de apoio (leitura livre: usadas também nos filtros do dashboard público) ----------

class LocalViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Local.objects.all()
    serializer_class = LocalSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class StatusViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Status.objects.all()
    serializer_class = StatusSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class TecnicoViewSet(viewsets.ReadOnlyModelViewSet):
    """Lista de técnicos com a carga atual de chamados (OCO004)."""

    serializer_class = TecnicoSerializer
    permission_classes = [IsAdministracao]

    def get_queryset(self):
        return Usuario.objects.filter(
            perfil=Usuario.Perfil.TECNICO, is_active=True
        ).annotate(
            carga_atual=Count(
                'alocacoes',
                filter=~Q(alocacoes__ocorrencia__status__nome__in=Status.ENCERRADOS),
            )
        )


# ---------- Ocorrências ----------

def notificar(ocorrencia, mensagem):
    Notificacao.objects.create(ocorrencia=ocorrencia, mensagem=mensagem)


class OcorrenciaViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                        mixins.CreateModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/ocorrencias/            OCO002 (Relator: as suas), OCO003 (Administração: fila),
                                      OCO006 (Técnico: as alocadas a ele)
    POST /api/ocorrencias/            OCO001 - Abertura de Ocorrência (Relator)
    POST /api/ocorrencias/{id}/status/     OCO003 - Triagem e Atualização de Status
    POST /api/ocorrencias/{id}/alocar/     OCO004 - Alocação de Técnicos
    POST /api/ocorrencias/{id}/desalocar/  OCO004 - fluxo alternativo (remoção de técnico)
    POST /api/ocorrencias/{id}/resolver/   OCO005 - Registro de Resolução
    """

    def get_queryset(self):
        usuario = self.request.user
        consulta = Ocorrencia.objects.select_related(
            'relator', 'local', 'categoria', 'status', 'tecnico_resolucao'
        ).prefetch_related('alocacoes__tecnico', 'fotos_resolucao')

        if usuario.perfil == Usuario.Perfil.RELATOR:
            consulta = consulta.filter(relator=usuario)
        elif usuario.perfil == Usuario.Perfil.TECNICO:
            consulta = consulta.filter(alocacoes__tecnico=usuario)

        filtros = self.request.query_params
        if filtros.get('abertas'):
            consulta = consulta.exclude(status__nome__in=Status.ENCERRADOS)
        if filtros.get('status'):
            consulta = consulta.filter(status__nome=filtros['status'])
        if filtros.get('local'):
            consulta = consulta.filter(local_id=filtros['local'])
        if filtros.get('categoria'):
            consulta = consulta.filter(categoria_id=filtros['categoria'])

        # A fila da Administração é ordenada da mais antiga para a mais nova (OCO003).
        if usuario.perfil == Usuario.Perfil.ADMINISTRACAO:
            consulta = consulta.order_by('data_abertura')
        return consulta.distinct()

    def get_serializer_class(self):
        if self.action == 'create':
            return OcorrenciaCriacaoSerializer
        return OcorrenciaSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsRelator()]
        if self.action in ('alterar_status', 'alocar', 'desalocar'):
            return [IsAdministracao()]
        if self.action == 'resolver':
            return [IsTecnico()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ocorrencia = serializer.save(relator=request.user, status=Status.get(Status.ABERTA))
        notificar(ocorrencia, f'Ocorrência {ocorrencia.protocolo} aberta.')
        return Response(OcorrenciaSerializer(ocorrencia, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    def _resposta(self, ocorrencia):
        ocorrencia = self.get_queryset().get(pk=ocorrencia.pk)
        return Response(OcorrenciaSerializer(ocorrencia, context={'request': self.request}).data)

    @action(detail=True, methods=['post'], url_path='status')
    @transaction.atomic
    def alterar_status(self, request, pk=None):
        ocorrencia = self.get_object()
        if ocorrencia.status.nome in Status.ENCERRADOS:
            raise ValidationError({'status': 'A ocorrência já está encerrada.'})
        serializer = AlteracaoStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        novo = serializer.validated_data['status']
        ocorrencia.status = Status.get(novo)
        if novo == Status.CANCELADA:
            ocorrencia.justificativa_cancelamento = serializer.validated_data['justificativa']
            ocorrencia.data_fechamento = timezone.now()
        ocorrencia.save()
        notificar(ocorrencia, f'Status de {ocorrencia.protocolo} alterado para {novo}.')
        return self._resposta(ocorrencia)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def alocar(self, request, pk=None):
        ocorrencia = self.get_object()
        if ocorrencia.status.nome not in (Status.EM_TRIAGEM, Status.EM_ANDAMENTO, Status.PENDENTE):
            raise ValidationError(
                {'status': 'Só é possível alocar técnicos a ocorrências em triagem, '
                           'em andamento ou pendentes.'}
            )
        serializer = AlocacaoEntradaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        novos = []
        for tecnico in serializer.validated_data['tecnicos']:
            _, criada = Alocacao.objects.get_or_create(ocorrencia=ocorrencia, tecnico=tecnico)
            if criada:
                novos.append(tecnico.nome)
        ocorrencia.status = Status.get(Status.EM_ANDAMENTO)
        ocorrencia.save(update_fields=['status'])
        if novos:
            notificar(ocorrencia, f'{", ".join(novos)} alocado(s) a {ocorrencia.protocolo}.')
        return self._resposta(ocorrencia)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def desalocar(self, request, pk=None):
        ocorrencia = self.get_object()
        if ocorrencia.status.nome == Status.RESOLVIDA:
            raise ValidationError({'status': 'A ocorrência já foi resolvida.'})
        serializer = DesalocacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tecnico = serializer.validated_data['tecnico']
        Alocacao.objects.filter(ocorrencia=ocorrencia, tecnico=tecnico).delete()
        notificar(ocorrencia, f'{tecnico.nome} desalocado(a) de {ocorrencia.protocolo}.')
        return self._resposta(ocorrencia)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def resolver(self, request, pk=None):
        ocorrencia = self.get_object()  # o queryset do técnico só tem as alocadas a ele
        if ocorrencia.status.nome not in (Status.EM_ANDAMENTO, Status.PENDENTE):
            raise ValidationError(
                {'status': 'Só é possível registrar a resolução de ocorrências em andamento '
                           'ou pendentes.'}
            )
        dados = request.data.copy()
        if hasattr(request.data, 'getlist'):
            dados.setlist('fotos', request.data.getlist('fotos'))
        serializer = ResolucaoSerializer(data=dados)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data

        for foto in dados.get('fotos', []):
            FotoResolucao.objects.create(ocorrencia=ocorrencia, arquivo=foto)

        if dados['resultado'] == ResolucaoSerializer.RESOLVIDA:
            ocorrencia.status = Status.get(Status.RESOLVIDA)
            ocorrencia.relatorio_resolucao = dados['relatorio']
            ocorrencia.data_fechamento = timezone.now()
            ocorrencia.tecnico_resolucao = request.user
            ocorrencia.save()
            notificar(ocorrencia, f'{ocorrencia.protocolo} resolvida por {request.user.nome}.')
        else:
            ocorrencia.status = Status.get(Status.PENDENTE)
            ocorrencia.save(update_fields=['status'])
            notificar(ocorrencia, f'{ocorrencia.protocolo} pendente: {dados["motivo"]}')
        return self._resposta(ocorrencia)


# ---------- Notificações ----------

class NotificacaoViewSet(viewsets.ReadOnlyModelViewSet):
    """Notificações das ocorrências que dizem respeito ao usuário logado."""

    serializer_class = NotificacaoSerializer

    def get_queryset(self):
        usuario = self.request.user
        consulta = Notificacao.objects.select_related('ocorrencia')
        if usuario.perfil == Usuario.Perfil.RELATOR:
            consulta = consulta.filter(ocorrencia__relator=usuario)
        elif usuario.perfil == Usuario.Perfil.TECNICO:
            consulta = consulta.filter(ocorrencia__alocacoes__tecnico=usuario).distinct()
        return consulta[:30]


# ---------- Dashboard ----------

@api_view(['GET'])
@permission_classes([AllowAny])
def indicadores(request):
    """BI001 e BI002 - Dashboard de indicadores. Aberto também ao acesso anônimo."""
    from datetime import date

    def data(nome):
        valor = request.query_params.get(nome)
        if not valor:
            return None
        try:
            return date.fromisoformat(valor)
        except ValueError:
            raise ValidationError({nome: 'Use o formato AAAA-MM-DD.'})

    local = request.query_params.get('local') or None
    return Response(dashboard.totalizacoes(data('inicio'), data('fim'), local))
