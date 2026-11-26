# USP SOS — PMR3304 Sistemas de Informação

Plataforma colaborativa para reportar e gerenciar problemas de infraestrutura no campus
(lâmpadas queimadas, vazamentos, mobiliário quebrado).

Grupo: Miguel Fernandes, Otávio Antunes da Silva e Tiago Cormes Buccelli C. de Melo.

Site publicado: https://usp-sos.onrender.com/

| Parte | Tecnologia | Pasta |
| --- | --- | --- |
| API (backend) | Django 5.2 + Django REST Framework, SQLite, autenticação por token | `backend/` |
| Interface (frontend) | React 18 (Vite), React Router, Bootstrap 5, Recharts | `frontend/` |

O backend só fornece dados em JSON (`/api/...`); todas as telas são do React, que consome a API.

## Como rodar localmente

Pré-requisitos: Python 3.11 ou mais novo e Node.js 18 ou mais novo.

**Terminal 1 — API:**

```
cd backend
python -m venv venv
venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Linux/macOS)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

**Terminal 2 — frontend:**

```
cd frontend
npm install
npm run dev
```

- Aplicação: http://localhost:5173/ (o Vite repassa `/api` e `/media` para o Django)
- API navegável: http://127.0.0.1:8000/api/
- Administrador do Django: http://127.0.0.1:8000/admin/

Para rodar tudo só pelo Django (como no deploy): `npm run build` na pasta `frontend` e depois
`python manage.py runserver`; a aplicação fica em http://127.0.0.1:8000/.

### Usuários de exemplo

O comando `seed` cria os usuários abaixo, todos com a senha **`uspsos2026`**, além de 7 locais,
6 categorias e cerca de 100 ocorrências distribuídas ao longo de 2026. Ele só age se não houver
ocorrências no banco; `python manage.py seed --apagar` recria tudo.

| Perfil | E-mail |
| --- | --- |
| Administração | `admin@usp.br` (também entra no `/admin/`) |
| Relator | `relator@usp.br` (outros: `bruno.lima@`, `carla.mendes@`, `diego.santos@usp.br`) |
| Técnico | `tecnico@usp.br` (outros: `fernanda.rocha@`, `bruno.alves@`, `juliana.prado@usp.br`) |

As ocorrências mais recentes da Ana (`relator@usp.br`) estão em cada etapa do processo e algumas
estão alocadas ao Carlos (`tecnico@usp.br`), para demonstrar todas as telas.

### Testes da API

```
cd backend
python manage.py test
```

Cobrem cadastro e login, acesso anônimo, permissões de cada perfil e o fluxo completo de uma
ocorrência (abertura, triagem, alocação de dois técnicos, remoção, resolução com fotos e dashboard).

## Requisitos do projeto

| Requisito | Onde está |
| --- | --- |
| Pelo menos dois atores com autenticação | Relator, Administração e Técnico (`Usuario.perfil`), login por e-mail e token |
| Sistema de cadastro | Tela Cadastro → `POST /api/auth/cadastro/` (só e-mail `@usp.br`; contas da Administração são criadas no `/admin/`) |
| Relação 1 × n | Local → Ocorrências (também Categoria, Status e Relator → Ocorrências) |
| Relação n × n | Ocorrência × Técnico, pela tabela `Alocacao` |
| Entidade multidimensional | `FATO_RESOLUCAO_OCORRENCIA`, visão calculada em `backend/sos/dashboard.py` |
| Tela de totalizações | Dashboard (logado) e Dashboard Público (anônimo) |
| API + frontend em framework JavaScript | Django REST Framework + React |

## Casos de uso

| Caso de uso | Tela (frontend) | API |
| --- | --- | --- |
| CAD001 Cadastro de Usuário | `/cadastro` | `POST /api/auth/cadastro/` |
| LOG001 Login | `/login` | `POST /api/auth/login/` |
| OCO001 Abertura de Ocorrência | `/ocorrencias/nova` | `POST /api/ocorrencias/` |
| OCO002 Acompanhamento de Ocorrência | `/ocorrencias` | `GET /api/ocorrencias/` (só as do relator) |
| OCO003 Triagem e Atualização de Status | `/fila` | `POST /api/ocorrencias/{id}/status/` |
| OCO004 Alocação de Técnicos | `/fila/{id}/alocar` | `GET /api/tecnicos/`, `POST /api/ocorrencias/{id}/alocar/` e `/desalocar/` |
| OCO005 Registro de Resolução | `/chamados/{id}/resolver` | `POST /api/ocorrencias/{id}/resolver/` |
| OCO006 Acompanhamento de Chamados Alocados | `/chamados` | `GET /api/ocorrencias/` (só as alocadas ao técnico) |
| BI001 Dashboard (usuário autenticado) | `/dashboard` | `GET /api/dashboard/` |
| BI002 Dashboard (acesso anônimo) | `/publico` | `GET /api/dashboard/` (única rota de dados aberta sem login) |

As notificações (`/notificacoes`, `GET /api/notificacoes/`) mostram a cada usuário os avisos das
ocorrências que lhe dizem respeito.

## Modelo de dados

Segue o diagrama entidade-relacionamento (versão 2), em `backend/sos/models.py`:

- `Usuario` (USUARIO): login por e-mail; `status_conta` é o `is_active` e `data_cadastro` é o `date_joined` do Django.
- `Local`, `Categoria` (com `setor_responsavel`) e `Status` (valores criados pela migração `0002`).
- `Ocorrencia`: inclui os dados da resolução (`relatorio_resolucao`, `data_fechamento`, `tecnico_resolucao`) e a `justificativa_cancelamento`.
- `Alocacao`: tabela do n × n, com restrição de unicidade no par (ocorrência, técnico).
- `FotoResolucao` e `Notificacao`.

A entidade multidimensional não é tabela: `dashboard.linhas_fato()` monta uma linha por ocorrência
com as dimensões Local, Categoria/Setor, Status e Tempo (mês, semestre letivo, abertura e
fechamento) e a medida `tempo_resolucao_horas`. `dashboard.totalizacoes()` agrega essas linhas:
ranking de prédios, tempo médio por setor, sazonalidade por categoria, totais por status e
semestre e o cubo Local × Categoria com totais.

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `backend/uspsos/` | Configurações (`settings.py`, `urls.py`) |
| `backend/sos/models.py` | Modelos |
| `backend/sos/serializers.py` | Conversão para JSON e validações |
| `backend/sos/views.py` | Endpoints da API (cada um indica o caso de uso) |
| `backend/sos/permissions.py` | Permissões por perfil |
| `backend/sos/dashboard.py` | Entidade multidimensional e totalizações |
| `backend/sos/management/commands/seed.py` | Dados de exemplo |
| `backend/sos/tests.py` | Testes da API |
| `frontend/src/pages/` | Telas (uma por caso de uso) |
| `frontend/src/components/` | Cabeçalho, rota protegida, detalhes da ocorrência e dashboard |
| `frontend/src/api.js` e `auth.jsx` | Chamadas à API e estado de login |
| `build.sh` | Script de build para o Render |

## Deploy no Render

Criar um *Web Service* a partir do repositório com:

- **Build Command:** `bash build.sh`
- **Start Command:** `cd backend && gunicorn uspsos.wsgi:application`
- **Variável de ambiente:** `SECRET_KEY` (valor aleatório)

O `build.sh` instala as dependências, gera o build do React, coleta os arquivos estáticos e recria
o banco com o `seed`. No plano gratuito o disco não é persistente: ocorrências e fotos criadas na
versão publicada se perdem quando o serviço reinicia.

Alternativa: publicar o frontend como *Static Site*, com Root Directory `frontend`, build
`npm ci && npm run build`, pasta `dist`, variáveis `VITE_BASE=/` e `VITE_API_URL` (endereço da
API) e uma regra de *rewrite* de `/*` para `/index.html`. O endereço do site entra na variável
`CORS_ALLOWED_ORIGINS` do backend.
