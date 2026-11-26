"""
python manage.py seed

Cria os dados de exemplo: usuários dos três perfis, locais, categorias e cerca de
80 ocorrências distribuídas ao longo de 2026, para que o dashboard tenha o que mostrar.
Só age se ainda não houver ocorrências no banco. Com --apagar, apaga as ocorrências
existentes antes de recriar.
"""

import random
from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from sos.models import (
    Alocacao, Categoria, Local, Notificacao, Ocorrencia, Status, Usuario,
)

SENHA = 'uspsos2026'

USUARIOS = [
    # e-mail, nome, perfil
    ('admin@usp.br', 'Marina Costa', Usuario.Perfil.ADMINISTRACAO),
    ('relator@usp.br', 'Ana Souza', Usuario.Perfil.RELATOR),
    ('bruno.lima@usp.br', 'Bruno Lima', Usuario.Perfil.RELATOR),
    ('carla.mendes@usp.br', 'Carla Mendes', Usuario.Perfil.RELATOR),
    ('diego.santos@usp.br', 'Diego Santos', Usuario.Perfil.RELATOR),
    ('tecnico@usp.br', 'Carlos Pereira', Usuario.Perfil.TECNICO),
    ('fernanda.rocha@usp.br', 'Fernanda Rocha', Usuario.Perfil.TECNICO),
    ('bruno.alves@usp.br', 'Bruno Alves', Usuario.Perfil.TECNICO),
    ('juliana.prado@usp.br', 'Juliana Prado', Usuario.Perfil.TECNICO),
]

LOCAIS = [
    'Biblioteca', 'Biênio', 'Prédio da Engenharia Civil', 'Prédio da Engenharia Elétrica',
    'Prédio da Engenharia Mecânica', 'Restaurante Central', 'Centro Esportivo',
]

# categoria: (setor responsável, faixa de horas para resolver, descrições)
CATEGORIAS = {
    'Elétrica': ('Manutenção Elétrica', (6, 72), [
        'Lâmpada queimada no corredor', 'Tomada sem energia na sala', 'Disjuntor desarmando',
        'Iluminação externa apagada', 'Interruptor quebrado',
    ]),
    'Hidráulica': ('Manutenção Hidráulica', (12, 160), [
        'Vazamento no banheiro', 'Torneira pingando', 'Descarga quebrada',
        'Bebedouro sem água', 'Infiltração no teto após a chuva',
    ]),
    'Mobiliário': ('Patrimônio', (48, 360), [
        'Cadeira quebrada', 'Mesa com o tampo solto', 'Porta do armário sem dobradiça',
        'Lousa danificada', 'Carteira com o encosto quebrado',
    ]),
    'Climatização': ('Manutenção Predial', (24, 300), [
        'Ar-condicionado sem refrigerar', 'Ventilador de teto parado',
        'Ar-condicionado pingando água', 'Janela emperrada sem ventilação',
    ]),
    'Limpeza': ('Zeladoria', (2, 24), [
        'Lixeira transbordando', 'Banheiro sem papel', 'Piso molhado e escorregadio',
        'Sala de aula suja após evento',
    ]),
    'Rede e Internet': ('Tecnologia da Informação', (4, 96), [
        'Wi-Fi sem sinal na sala', 'Ponto de rede sem conexão', 'Projetor não reconhece o cabo HDMI',
    ]),
}

# Peso de cada mês no volume geral (férias de julho com menos ocorrências).
PESO_MES = {2: 0.6, 3: 1.2, 4: 1.1, 5: 1.1, 6: 1.0, 7: 0.4, 8: 1.1, 9: 1.1, 10: 1.2, 11: 1.0}
# Categorias sazonais: climatização no calor, hidráulica nas chuvas.
SAZONAL = {
    'Climatização': {2: 2.5, 3: 2.0, 10: 1.8, 11: 2.5, 6: 0.3, 7: 0.3},
    'Hidráulica': {2: 2.0, 3: 1.8, 11: 1.8, 6: 0.5, 7: 0.5, 8: 0.6},
}


class Command(BaseCommand):
    help = 'Cria usuários, locais, categorias e ocorrências de exemplo.'

    def add_arguments(self, parser):
        parser.add_argument('--apagar', action='store_true',
                            help='Apaga as ocorrências existentes antes de recriar.')

    @transaction.atomic
    def handle(self, *args, **options):
        if options['apagar']:
            Ocorrencia.objects.all().delete()
        if Ocorrencia.objects.exists():
            self.stdout.write('Já existem ocorrências no banco; nada foi feito.')
            return

        rng = random.Random(2026)
        usuarios = self._usuarios()
        relatores = [u for u in usuarios if u.perfil == Usuario.Perfil.RELATOR]
        tecnicos = [u for u in usuarios if u.perfil == Usuario.Perfil.TECNICO]
        locais = [Local.objects.get_or_create(nome=nome)[0] for nome in LOCAIS]
        categorias = {
            nome: Categoria.objects.get_or_create(nome=nome, defaults={'setor_responsavel': setor})[0]
            for nome, (setor, _, _) in CATEGORIAS.items()
        }
        status = {s.nome: s for s in Status.objects.all()}

        # Pesos dos locais: a Biblioteca e o Biênio concentram mais problemas.
        pesos_locais = [3, 2.5, 1, 1.5, 1.2, 2, 0.8]
        agora = timezone.now()
        fuso = timezone.get_current_timezone()

        criadas = 0
        for mes, peso in PESO_MES.items():
            for nome_cat, (setor, (h_min, h_max), descricoes) in CATEGORIAS.items():
                media = peso * SAZONAL.get(nome_cat, {}).get(mes, 1.0) * 1.8
                quantidade = max(0, int(media + rng.uniform(-1.0, 1.5)))
                for _ in range(quantidade):
                    dia = rng.randint(1, 28)
                    abertura = timezone.make_aware(
                        datetime(2026, mes, dia, rng.randint(7, 21), rng.randint(0, 59)), fuso
                    )
                    if abertura > agora:
                        continue
                    self._ocorrencia(
                        rng, abertura, agora, rng.choices(locais, pesos_locais)[0],
                        categorias[nome_cat], rng.choice(descricoes), (h_min, h_max),
                        rng.choice(relatores), tecnicos, status,
                    )
                    criadas += 1

        criadas += self._demonstracao(agora, locais, categorias, usuarios, status)

        self.stdout.write(self.style.SUCCESS(
            f'{len(usuarios)} usuários, {len(locais)} locais, {len(categorias)} categorias e '
            f'{criadas} ocorrências criados. Senha de todos os usuários: {SENHA}'
        ))

    def _demonstracao(self, agora, locais, categorias, usuarios, status):
        """Ocorrências recentes em cada etapa do processo, abertas pela Ana (relator@usp.br)
        e alocadas ao Carlos (tecnico@usp.br), para demonstrar todas as telas."""
        ana = next(u for u in usuarios if u.email == 'relator@usp.br')
        carlos = next(u for u in usuarios if u.email == 'tecnico@usp.br')
        fernanda = next(u for u in usuarios if u.email == 'fernanda.rocha@usp.br')
        casos = [
            # local, categoria, descrição, status, dias atrás, técnicos
            (0, 'Elétrica', 'Lâmpadas queimadas no 2º andar', 'Aberta', 1, []),
            (1, 'Mobiliário', 'Cadeiras quebradas na sala B1-12', 'Em Triagem', 2, []),
            (0, 'Hidráulica', 'Vazamento no banheiro do térreo', 'Em Andamento', 3,
             [carlos, fernanda]),
            (3, 'Climatização', 'Ar-condicionado sem refrigerar no laboratório', 'Pendente', 6,
             [carlos]),
            (5, 'Limpeza', 'Piso molhado na entrada do refeitório', 'Em Andamento', 1, [carlos]),
        ]
        for i_local, nome_cat, descricao, situacao, dias, alocados in casos:
            abertura = agora - timedelta(days=dias, hours=2)
            ocorrencia = Ocorrencia.objects.create(
                descricao=descricao, local=locais[i_local], categoria=categorias[nome_cat],
                relator=ana, status=status[situacao], data_abertura=abertura,
            )
            Notificacao.objects.create(ocorrencia=ocorrencia, data_hora=abertura,
                                       mensagem=f'Ocorrência {ocorrencia.protocolo} aberta.')
            for tecnico in alocados:
                Alocacao.objects.create(ocorrencia=ocorrencia, tecnico=tecnico,
                                        data_alocacao=abertura + timedelta(hours=1))
            if alocados:
                Notificacao.objects.create(
                    ocorrencia=ocorrencia, data_hora=abertura + timedelta(hours=1),
                    mensagem=f'{", ".join(t.nome for t in alocados)} alocado(s) a '
                             f'{ocorrencia.protocolo}.',
                )
            if situacao == 'Pendente':
                Notificacao.objects.create(
                    ocorrencia=ocorrencia, data_hora=abertura + timedelta(days=1),
                    mensagem=f'{ocorrencia.protocolo} pendente: aguardando peça de reposição',
                )
        return len(casos)

    def _usuarios(self):
        usuarios = []
        for email, nome, perfil in USUARIOS:
            usuario, criado = Usuario.objects.get_or_create(
                email=email, defaults={'nome': nome, 'perfil': perfil}
            )
            if criado:
                usuario.set_password(SENHA)
                if perfil == Usuario.Perfil.ADMINISTRACAO:
                    # A conta da Administração também entra no /admin/ do Django.
                    usuario.is_staff = True
                    usuario.is_superuser = True
                usuario.save()
            usuarios.append(usuario)
        return usuarios

    def _ocorrencia(self, rng, abertura, agora, local, categoria, descricao, horas,
                    relator, tecnicos, status):
        idade_dias = (agora - abertura).days
        # Ocorrências antigas quase sempre já foram resolvidas; as recentes ainda estão abertas.
        if idade_dias > 30:
            situacao = rng.choices(
                ['Resolvida', 'Cancelada', 'Pendente'], [0.88, 0.08, 0.04]
            )[0]
        else:
            situacao = rng.choices(
                ['Aberta', 'Em Triagem', 'Em Andamento', 'Pendente', 'Resolvida'],
                [0.25, 0.15, 0.25, 0.1, 0.25],
            )[0]

        ocorrencia = Ocorrencia.objects.create(
            descricao=descricao, local=local, categoria=categoria, relator=relator,
            status=status[situacao], data_abertura=abertura,
        )
        Notificacao.objects.create(
            ocorrencia=ocorrencia, mensagem=f'Ocorrência {ocorrencia.protocolo} aberta.',
            data_hora=abertura,
        )

        if situacao == 'Cancelada':
            ocorrencia.justificativa_cancelamento = 'Ocorrência duplicada.'
            ocorrencia.data_fechamento = abertura + timedelta(hours=rng.randint(2, 24))
            ocorrencia.save()
            return

        if situacao in ('Em Andamento', 'Pendente', 'Resolvida'):
            alocacao = abertura + timedelta(hours=rng.randint(1, 12))
            alocados = rng.sample(tecnicos, rng.choices([1, 2], [0.7, 0.3])[0])
            for tecnico in alocados:
                Alocacao.objects.create(ocorrencia=ocorrencia, tecnico=tecnico,
                                        data_alocacao=alocacao)
            Notificacao.objects.create(
                ocorrencia=ocorrencia, data_hora=alocacao,
                mensagem=f'{", ".join(t.nome for t in alocados)} alocado(s) a {ocorrencia.protocolo}.',
            )

            if situacao == 'Resolvida':
                fechamento = abertura + timedelta(hours=rng.uniform(*horas))
                if fechamento > agora:
                    fechamento = agora - timedelta(hours=1)
                ocorrencia.data_fechamento = fechamento
                ocorrencia.tecnico_resolucao = alocados[0]
                ocorrencia.relatorio_resolucao = 'Reparo concluído e local verificado.'
                ocorrencia.save()
                Notificacao.objects.create(
                    ocorrencia=ocorrencia, data_hora=fechamento,
                    mensagem=f'{ocorrencia.protocolo} resolvida por {alocados[0].nome}.',
                )
