"""
Entidade multidimensional FATO_RESOLUCAO_OCORRENCIA e totalizações do dashboard.

O fato não é uma tabela do banco: é uma visão calculada sobre OCORRENCIA, com uma
linha por ocorrência. Cada linha tem as dimensões Local, Categoria (e o setor
responsável), Status e Tempo (abertura e fechamento) e a medida tempo_resolucao_horas,
que fica vazia enquanto a ocorrência não é resolvida.

As totalizações (BI001 e BI002) são agregações dessas linhas.
"""

from collections import Counter, defaultdict
from datetime import datetime, time

from django.utils import timezone

from .models import Ocorrencia, Status

MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']


def semestre_letivo(data):
    """Semestre letivo da USP: 1º de março a julho, 2º de agosto a dezembro."""
    return f'{data.year}.{1 if data.month <= 7 else 2}'


def linhas_fato(ocorrencias):
    """Monta as linhas de FATO_RESOLUCAO_OCORRENCIA a partir das ocorrências."""
    linhas = []
    for o in ocorrencias.select_related('local', 'categoria', 'status'):
        abertura = timezone.localtime(o.data_abertura)
        fechamento = timezone.localtime(o.data_fechamento) if o.data_fechamento else None
        linhas.append({
            'protocolo': o.protocolo,
            'local': o.local.nome,
            'categoria': o.categoria.nome,
            'setor': o.categoria.setor_responsavel,
            'status': o.status.nome,
            # Dimensão Tempo: dia, mês, ano e semestre letivo extraídos das datas.
            'abertura': abertura,
            'mes_abertura': (abertura.year, abertura.month),
            'semestre_abertura': semestre_letivo(abertura),
            'fechamento': fechamento,
            # Medida.
            'tempo_resolucao_horas': o.tempo_resolucao_horas,
        })
    return linhas


def _media(valores):
    valores = [v for v in valores if v is not None]
    return round(sum(valores) / len(valores), 1) if valores else None


def filtrar(ocorrencias, inicio=None, fim=None, local=None):
    """Filtros do dashboard: período (data de abertura) e local."""
    fuso = timezone.get_current_timezone()
    if inicio:
        ocorrencias = ocorrencias.filter(
            data_abertura__gte=timezone.make_aware(datetime.combine(inicio, time.min), fuso)
        )
    if fim:
        ocorrencias = ocorrencias.filter(
            data_abertura__lte=timezone.make_aware(datetime.combine(fim, time.max), fuso)
        )
    if local:
        ocorrencias = ocorrencias.filter(local_id=local)
    return ocorrencias


def totalizacoes(inicio=None, fim=None, local=None):
    """Indicadores do dashboard, calculados sobre as linhas do fato."""
    linhas = linhas_fato(filtrar(Ocorrencia.objects.all(), inicio, fim, local))

    # Resumo.
    contagem_status = Counter(linha['status'] for linha in linhas)
    resolvidas = [linha for linha in linhas if linha['tempo_resolucao_horas'] is not None]
    resumo = {
        'total': len(linhas),
        'em_aberto': sum(
            n for nome, n in contagem_status.items() if nome not in Status.ENCERRADOS
        ),
        'resolvidas': contagem_status.get(Status.RESOLVIDA, 0),
        'canceladas': contagem_status.get(Status.CANCELADA, 0),
        'tempo_medio_horas': _media(linha['tempo_resolucao_horas'] for linha in resolvidas),
    }

    # Prédio com maior volume de ocorrências (ranking por local).
    por_local = [
        {'local': nome, 'total': n}
        for nome, n in Counter(linha['local'] for linha in linhas).most_common()
    ]

    # Totais por status, na ordem do processo.
    por_status = [
        {'status': nome, 'total': contagem_status.get(nome, 0)} for nome in Status.TODOS
    ]

    # Tempo médio de resolução por setor responsável (só ocorrências resolvidas).
    tempos_por_setor = defaultdict(list)
    for linha in resolvidas:
        tempos_por_setor[linha['setor']].append(linha['tempo_resolucao_horas'])
    tempo_medio_por_setor = sorted(
        (
            {'setor': setor, 'tempo_medio_horas': _media(tempos), 'resolvidas': len(tempos)}
            for setor, tempos in tempos_por_setor.items()
        ),
        key=lambda item: item['tempo_medio_horas'],
        reverse=True,
    )

    # Sazonalidade: ocorrências por categoria e mês de abertura.
    meses = sorted({linha['mes_abertura'] for linha in linhas})
    categorias = sorted({linha['categoria'] for linha in linhas})
    contagem_mes = Counter((linha['categoria'], linha['mes_abertura']) for linha in linhas)
    sazonalidade = {
        'meses': [f'{MESES[m - 1]}/{str(a)[2:]}' for a, m in meses],
        'series': [
            {'categoria': cat, 'valores': [contagem_mes.get((cat, mes), 0) for mes in meses]}
            for cat in categorias
        ],
    }

    # Cubo Local × Categoria com totais de linha, de coluna e geral.
    locais = [item['local'] for item in por_local]
    contagem_cubo = Counter((linha['local'], linha['categoria']) for linha in linhas)
    valores = [[contagem_cubo.get((loc, cat), 0) for cat in categorias] for loc in locais]
    cubo = {
        'linhas': locais,
        'colunas': categorias,
        'valores': valores,
        'total_linhas': [sum(linha) for linha in valores],
        'total_colunas': [sum(col) for col in zip(*valores)] if valores else [],
        'total': len(linhas),
    }

    # Por semestre letivo.
    por_semestre = [
        {'semestre': sem, 'total': n}
        for sem, n in sorted(Counter(linha['semestre_abertura'] for linha in linhas).items())
    ]

    return {
        'resumo': resumo,
        'por_local': por_local,
        'por_status': por_status,
        'tempo_medio_por_setor': tempo_medio_por_setor,
        'sazonalidade': sazonalidade,
        'por_semestre': por_semestre,
        'cubo': cubo,
    }
