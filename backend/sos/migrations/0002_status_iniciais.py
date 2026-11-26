"""Cria os valores fixos da tabela STATUS."""

from django.db import migrations

STATUS = ['Aberta', 'Em Triagem', 'Em Andamento', 'Pendente', 'Resolvida', 'Cancelada']


def criar_status(apps, schema_editor):
    Status = apps.get_model('sos', 'Status')
    for nome in STATUS:
        Status.objects.get_or_create(nome=nome)


def remover_status(apps, schema_editor):
    apps.get_model('sos', 'Status').objects.filter(nome__in=STATUS).delete()


class Migration(migrations.Migration):

    dependencies = [('sos', '0001_inicial')]

    operations = [migrations.RunPython(criar_status, remover_status)]
