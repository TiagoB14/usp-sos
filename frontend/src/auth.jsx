// Estado de autenticação compartilhado pelas telas (usuário logado e token).
import { createContext, useContext, useState } from 'react'
import { api } from './api'

const AuthContext = createContext(null)

// Tela inicial de cada perfil depois do login (LOG001).
export const TELA_INICIAL = {
  RELATOR: '/ocorrencias',
  ADMINISTRACAO: '/fila',
  TECNICO: '/chamados',
}

function usuarioSalvo() {
  try {
    return JSON.parse(localStorage.getItem('usuario'))
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(usuarioSalvo)

  async function entrar(email, senha) {
    const dados = await api('auth/login/', { method: 'POST', body: { email, senha }, semToken: true })
    localStorage.setItem('token', dados.token)
    localStorage.setItem('usuario', JSON.stringify(dados.usuario))
    setUsuario(dados.usuario)
    return dados.usuario
  }

  async function sair() {
    // Limpa o navegador primeiro, para nenhuma tela usar o token enquanto ele é apagado no servidor.
    const token = localStorage.getItem('token')
    localStorage.removeItem('token')
    localStorage.removeItem('usuario')
    setUsuario(null)
    if (token) {
      api('auth/logout/', { method: 'POST', token }).catch(() => {})
    }
  }

  return (
    <AuthContext.Provider value={{ usuario, entrar, sair }}>{children}</AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
