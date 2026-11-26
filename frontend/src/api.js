// Comunicação com a API do Django. O token do login vai no cabeçalho Authorization.

// Vazio: mesma origem (Vite em desenvolvimento ou Django em produção).
// Se o frontend for publicado em outro endereço, defina VITE_API_URL no build.
const BASE = import.meta.env.VITE_API_URL || ''

export class ErroApi extends Error {
  constructor(dados, status) {
    super(mensagemDeErro(dados))
    this.dados = dados
    this.status = status
  }
}

// Junta as mensagens de erro do Django REST Framework num texto só.
function mensagemDeErro(dados) {
  if (!dados) return 'Não foi possível falar com o servidor.'
  if (typeof dados === 'string') return dados
  if (dados.detail) return dados.detail
  return Object.values(dados)
    .map((msgs) => (Array.isArray(msgs) ? msgs.join(' ') : String(msgs)))
    .join(' ')
}

// semToken: para login e cadastro, que não devem enviar um token antigo.
// token: envia um token específico (usado no logout, depois de limpar o navegador).
export async function api(caminho, { method = 'GET', body, form, semToken = false, token: tokenFixo } = {}) {
  const headers = {}
  const token = semToken ? null : tokenFixo || localStorage.getItem('token')
  if (token) headers.Authorization = `Token ${token}`

  let corpo
  if (form) {
    corpo = form // FormData: o navegador define o Content-Type (multipart)
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    corpo = JSON.stringify(body)
  }

  let resposta
  try {
    resposta = await fetch(`${BASE}/api/${caminho}`, { method, headers, body: corpo })
  } catch {
    throw new ErroApi(null, 0)
  }
  if (resposta.status === 204) return null
  const dados = await resposta.json().catch(() => null)
  if (!resposta.ok) {
    if (resposta.status === 401 && token && !tokenFixo) {
      // Token expirado ou removido: volta para o login.
      localStorage.removeItem('token')
      localStorage.removeItem('usuario')
      window.location.href = '/login'
    }
    throw new ErroApi(dados, resposta.status)
  }
  return dados
}

export function formatarData(valor, comHora = true) {
  if (!valor) return '—'
  const data = new Date(valor)
  return comHora
    ? data.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })
    : data.toLocaleDateString('pt-BR')
}

export function formatarHoras(horas) {
  if (horas === null || horas === undefined) return '—'
  if (horas < 24) return `${horas.toLocaleString('pt-BR', { maximumFractionDigits: 1 })} h`
  return `${(horas / 24).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} dias`
}
