"""Testes da API: autenticação, permissões por perfil e o fluxo completo de uma ocorrência.

python manage.py test
"""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APITestCase

from .models import Categoria, Local, Ocorrencia, Status, Usuario


def imagem_png(nome='foto.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10), 'red').save(buffer, 'PNG')
    return SimpleUploadedFile(nome, buffer.getvalue(), content_type='image/png')


class BaseTest(APITestCase):
    def setUp(self):
        self.relator = Usuario.objects.create_user('ana@usp.br', 'senha-forte-1', nome='Ana',
                                                   perfil=Usuario.Perfil.RELATOR)
        self.outro_relator = Usuario.objects.create_user('beto@usp.br', 'senha-forte-1',
                                                         nome='Beto')
        self.admin = Usuario.objects.create_user('adm@usp.br', 'senha-forte-1', nome='Adm',
                                                 perfil=Usuario.Perfil.ADMINISTRACAO)
        self.tecnico = Usuario.objects.create_user('tec@usp.br', 'senha-forte-1', nome='Tec',
                                                   perfil=Usuario.Perfil.TECNICO)
        self.tecnico2 = Usuario.objects.create_user('tec2@usp.br', 'senha-forte-1', nome='Tec2',
                                                    perfil=Usuario.Perfil.TECNICO)
        self.local = Local.objects.create(nome='Biblioteca')
        self.categoria = Categoria.objects.create(nome='Elétrica',
                                                  setor_responsavel='Manutenção Elétrica')

    def entrar(self, usuario):
        self.client.force_authenticate(usuario)

    def abrir_ocorrencia(self):
        self.entrar(self.relator)
        resposta = self.client.post('/api/ocorrencias/', {
            'local': self.local.id, 'categoria': self.categoria.id,
            'descricao': 'Lâmpada queimada', 'foto': imagem_png(),
        }, format='multipart')
        self.assertEqual(resposta.status_code, 201, resposta.data)
        return resposta.data


class AutenticacaoTest(BaseTest):
    def test_cadastro_e_login(self):
        resposta = self.client.post('/api/auth/cadastro/', {
            'nome': 'Nova Pessoa', 'email': 'nova@usp.br', 'senha': 'Campus#2026x',
            'confirmacao_senha': 'Campus#2026x', 'perfil': 'RELATOR',
        })
        self.assertEqual(resposta.status_code, 201, resposta.data)
        resposta = self.client.post('/api/auth/login/', {'email': 'nova@usp.br',
                                                         'senha': 'Campus#2026x'})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('token', resposta.data)
        self.assertEqual(resposta.data['usuario']['perfil'], 'RELATOR')

    def test_cadastro_exige_email_usp_e_bloqueia_administracao(self):
        base = {'nome': 'X', 'senha': 'Campus#2026x', 'confirmacao_senha': 'Campus#2026x'}
        r = self.client.post('/api/auth/cadastro/', {**base, 'email': 'x@gmail.com',
                                                     'perfil': 'RELATOR'})
        self.assertEqual(r.status_code, 400)
        r = self.client.post('/api/auth/cadastro/', {**base, 'email': 'x@usp.br',
                                                     'perfil': 'ADMINISTRACAO'})
        self.assertEqual(r.status_code, 400)

    def test_cadastro_email_repetido_e_senhas_diferentes(self):
        base = {'nome': 'X', 'perfil': 'RELATOR', 'senha': 'Campus#2026x'}
        r = self.client.post('/api/auth/cadastro/', {**base, 'email': 'ana@usp.br',
                                                     'confirmacao_senha': 'Campus#2026x'})
        self.assertIn('email', r.data)
        r = self.client.post('/api/auth/cadastro/', {**base, 'email': 'y@usp.br',
                                                     'confirmacao_senha': 'outra'})
        self.assertIn('confirmacao_senha', r.data)

    def test_login_invalido(self):
        r = self.client.post('/api/auth/login/', {'email': 'ana@usp.br', 'senha': 'errada'})
        self.assertEqual(r.status_code, 400)

    def test_anonimo_so_acessa_dashboard(self):
        self.assertEqual(self.client.get('/api/dashboard/').status_code, 200)
        self.assertEqual(self.client.get('/api/ocorrencias/').status_code, 401)


class FluxoOcorrenciaTest(BaseTest):
    def test_fluxo_completo(self):
        dados = self.abrir_ocorrencia()
        self.assertEqual(dados['status'], Status.ABERTA)
        self.assertEqual(dados['protocolo'], f'OC-{dados["id"]:05d}')
        url = f'/api/ocorrencias/{dados["id"]}'

        # Só a Administração faz a triagem.
        self.assertEqual(self.client.post(f'{url}/status/', {'status': 'Em Triagem'}).status_code,
                         403)
        self.entrar(self.admin)
        r = self.client.post(f'{url}/status/', {'status': 'Em Triagem'})
        self.assertEqual(r.data['status'], Status.EM_TRIAGEM)

        # Alocação de dois técnicos (n×n).
        r = self.client.post(f'{url}/alocar/', {'tecnicos': [self.tecnico.id, self.tecnico2.id]},
                             format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['status'], Status.EM_ANDAMENTO)
        self.assertEqual(len(r.data['tecnicos']), 2)
        tecnicos = {t['id']: t['carga_atual'] for t in self.client.get('/api/tecnicos/').data}
        self.assertEqual(tecnicos[self.tecnico.id], 1)

        # Desaloca um deles.
        self.client.post(f'{url}/desalocar/', {'tecnico': self.tecnico2.id})

        # Técnico vê o chamado alocado e registra a resolução com fotos.
        self.entrar(self.tecnico)
        self.assertEqual(len(self.client.get('/api/ocorrencias/').data), 1)
        r = self.client.post(f'{url}/resolver/', {
            'resultado': 'RESOLVIDA', 'relatorio': 'Lâmpada trocada.',
            'fotos': [imagem_png('a.png'), imagem_png('b.png')],
        }, format='multipart')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['status'], Status.RESOLVIDA)
        self.assertEqual(r.data['tecnico_resolucao'], 'Tec')
        self.assertEqual(len(r.data['fotos_resolucao']), 2)
        self.assertIsNotNone(r.data['data_fechamento'])

        # Técnico desalocado não vê a ocorrência.
        self.entrar(self.tecnico2)
        self.assertEqual(len(self.client.get('/api/ocorrencias/').data), 0)

        # Relator acompanha e recebe notificações.
        self.entrar(self.relator)
        self.assertEqual(self.client.get(f'{url}/').data['status'], Status.RESOLVIDA)
        self.assertGreaterEqual(len(self.client.get('/api/notificacoes/').data), 4)

        # Dashboard conta a resolvida.
        self.client.force_authenticate(None)
        resumo = self.client.get('/api/dashboard/').data['resumo']
        self.assertEqual(resumo['resolvidas'], 1)
        self.assertIsNotNone(resumo['tempo_medio_horas'])

    def test_relator_ve_so_as_suas(self):
        self.abrir_ocorrencia()
        self.entrar(self.outro_relator)
        self.assertEqual(len(self.client.get('/api/ocorrencias/').data), 0)

    def test_cancelamento_exige_justificativa(self):
        dados = self.abrir_ocorrencia()
        self.entrar(self.admin)
        url = f'/api/ocorrencias/{dados["id"]}/status/'
        self.assertEqual(self.client.post(url, {'status': 'Cancelada'}).status_code, 400)
        r = self.client.post(url, {'status': 'Cancelada', 'justificativa': 'Duplicada'})
        self.assertEqual(r.data['status'], Status.CANCELADA)

    def test_nao_aloca_ocorrencia_aberta(self):
        dados = self.abrir_ocorrencia()
        self.entrar(self.admin)
        r = self.client.post(f'/api/ocorrencias/{dados["id"]}/alocar/',
                             {'tecnicos': [self.tecnico.id]}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_pendente_exige_motivo(self):
        dados = self.abrir_ocorrencia()
        ocorrencia = Ocorrencia.objects.get(pk=dados['id'])
        ocorrencia.status = Status.get(Status.EM_ANDAMENTO)
        ocorrencia.save()
        ocorrencia.alocacoes.create(tecnico=self.tecnico)
        self.entrar(self.tecnico)
        url = f'/api/ocorrencias/{dados["id"]}/resolver/'
        self.assertEqual(self.client.post(url, {'resultado': 'PENDENTE'}).status_code, 400)
        r = self.client.post(url, {'resultado': 'PENDENTE', 'motivo': 'Aguardando peça'})
        self.assertEqual(r.data['status'], Status.PENDENTE)

    def test_tecnico_nao_abre_ocorrencia(self):
        self.entrar(self.tecnico)
        r = self.client.post('/api/ocorrencias/', {'local': self.local.id,
                                                   'categoria': self.categoria.id,
                                                   'descricao': 'x'})
        self.assertEqual(r.status_code, 403)
