"""
Modelos do USP SOS, seguindo o diagrama entidade-relacionamento (versão 2).

Tabelas: USUARIO, LOCAL, CATEGORIA, STATUS, OCORRENCIA, ALOCACAO,
FOTO_RESOLUCAO e NOTIFICACAO.

- 1×n: um Local (e também uma Categoria, um Status e um Relator) tem várias Ocorrências.
- n×n: Ocorrência × Técnico, pela tabela Alocacao.
- A resolução não é entidade: relatório, data de fechamento e técnico que resolveu
  são atributos da própria Ocorrência.
- A entidade multidimensional (FATO_RESOLUCAO_OCORRENCIA) não é tabela: é calculada
  a partir das ocorrências em sos/dashboard.py.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UsuarioManager(BaseUserManager):
    """Gerenciador do usuário com login por e-mail (sem o campo username)."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('O e-mail é obrigatório.')
        email = self.normalize_email(email).lower()
        usuario = self.model(email=email, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('perfil', Usuario.Perfil.ADMINISTRACAO)
        return self._create_user(email, password, **extra_fields)


class Usuario(AbstractUser):
    """USUARIO. status_conta é o is_active e data_cadastro é o date_joined do Django."""

    class Perfil(models.TextChoices):
        RELATOR = 'RELATOR', 'Relator'
        TECNICO = 'TECNICO', 'Técnico'
        ADMINISTRACAO = 'ADMINISTRACAO', 'Administração'

    username = None
    first_name = None
    last_name = None

    nome = models.CharField('nome completo', max_length=150)
    email = models.EmailField('e-mail', unique=True)
    perfil = models.CharField(max_length=20, choices=Perfil.choices, default=Perfil.RELATOR)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nome']

    objects = UsuarioManager()

    class Meta:
        verbose_name = 'usuário'
        verbose_name_plural = 'usuários'
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} ({self.get_perfil_display()})'

    def get_full_name(self):
        return self.nome

    def get_short_name(self):
        return self.nome.split(' ')[0] if self.nome else self.email


class Local(models.Model):
    """LOCAL: prédio ou espaço do campus."""

    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = 'local'
        verbose_name_plural = 'locais'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Categoria(models.Model):
    """CATEGORIA do problema, com o setor responsável pelo reparo."""

    nome = models.CharField(max_length=100, unique=True)
    setor_responsavel = models.CharField('setor responsável', max_length=100)

    class Meta:
        verbose_name = 'categoria'
        verbose_name_plural = 'categorias'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Status(models.Model):
    """STATUS da ocorrência. Os valores são criados pela migração 0002."""

    ABERTA = 'Aberta'
    EM_TRIAGEM = 'Em Triagem'
    EM_ANDAMENTO = 'Em Andamento'
    PENDENTE = 'Pendente'
    RESOLVIDA = 'Resolvida'
    CANCELADA = 'Cancelada'
    TODOS = [ABERTA, EM_TRIAGEM, EM_ANDAMENTO, PENDENTE, RESOLVIDA, CANCELADA]
    ENCERRADOS = [RESOLVIDA, CANCELADA]

    nome = models.CharField(max_length=30, unique=True)

    class Meta:
        verbose_name = 'status'
        verbose_name_plural = 'status'
        ordering = ['id']

    def __str__(self):
        return self.nome

    @classmethod
    def get(cls, nome):
        return cls.objects.get(nome=nome)


class Ocorrencia(models.Model):
    """OCORRENCIA: problema de infraestrutura aberto por um Relator."""

    protocolo = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    descricao = models.CharField('descrição', max_length=500)
    foto = models.ImageField(upload_to='ocorrencias/', blank=True)
    data_abertura = models.DateTimeField(default=timezone.now)
    data_fechamento = models.DateTimeField(null=True, blank=True)
    relatorio_resolucao = models.CharField('relatório da resolução', max_length=1000, blank=True)
    justificativa_cancelamento = models.CharField(max_length=500, blank=True)

    relator = models.ForeignKey(
        Usuario, on_delete=models.PROTECT, related_name='ocorrencias_abertas'
    )
    local = models.ForeignKey(Local, on_delete=models.PROTECT, related_name='ocorrencias')
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='ocorrencias')
    status = models.ForeignKey(Status, on_delete=models.PROTECT, related_name='ocorrencias')
    tecnico_resolucao = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='ocorrencias_resolvidas',
    )

    # Relação n×n com os técnicos, pela tabela ALOCACAO.
    tecnicos = models.ManyToManyField(
        Usuario, through='Alocacao', related_name='ocorrencias_alocadas', blank=True
    )

    class Meta:
        verbose_name = 'ocorrência'
        verbose_name_plural = 'ocorrências'
        ordering = ['-data_abertura']

    def __str__(self):
        return f'{self.protocolo} - {self.local} - {self.categoria}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Protocolo sequencial e legível (OC-00001), gerado a partir do id.
        if not self.protocolo:
            self.protocolo = f'OC-{self.pk:05d}'
            super().save(update_fields=['protocolo'])

    @property
    def tempo_resolucao_horas(self):
        """Medida da entidade multidimensional: fechamento menos abertura, em horas."""
        if not self.data_fechamento:
            return None
        return (self.data_fechamento - self.data_abertura).total_seconds() / 3600


class Alocacao(models.Model):
    """ALOCACAO: tabela da relação n×n entre Ocorrência e Técnico."""

    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, related_name='alocacoes')
    tecnico = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='alocacoes')
    data_alocacao = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'alocação'
        verbose_name_plural = 'alocações'
        # PK composta do diagrama: o mesmo técnico não é alocado duas vezes à mesma ocorrência.
        constraints = [
            models.UniqueConstraint(fields=['ocorrencia', 'tecnico'], name='alocacao_unica'),
        ]

    def __str__(self):
        return f'{self.ocorrencia.protocolo} - {self.tecnico.nome}'


class FotoResolucao(models.Model):
    """FOTO_RESOLUCAO: fotos enviadas pelo técnico (atributo multivalorado, 1FN)."""

    ocorrencia = models.ForeignKey(
        Ocorrencia, on_delete=models.CASCADE, related_name='fotos_resolucao'
    )
    arquivo = models.ImageField('caminho do arquivo', upload_to='resolucoes/')

    class Meta:
        verbose_name = 'foto da resolução'
        verbose_name_plural = 'fotos da resolução'

    def __str__(self):
        return f'Foto de {self.ocorrencia.protocolo}'


class Notificacao(models.Model):
    """NOTIFICACAO de uma ocorrência. Quem recebe é derivado da ocorrência:
    o relator, os técnicos alocados e a Administração."""

    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, related_name='notificacoes')
    mensagem = models.CharField(max_length=255)
    data_hora = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'notificação'
        verbose_name_plural = 'notificações'
        ordering = ['-data_hora']

    def __str__(self):
        return f'{self.ocorrencia.protocolo}: {self.mensagem}'
