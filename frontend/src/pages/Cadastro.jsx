// CAD001 - Cadastro de Usuário
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Alerta } from '../components/comum'

const VAZIO = { nome: '', email: '', senha: '', confirmacao_senha: '', perfil: 'RELATOR' }

export default function Cadastro() {
  const navigate = useNavigate()
  const [dados, setDados] = useState(VAZIO)
  const [erros, setErros] = useState({})
  const [enviando, setEnviando] = useState(false)

  function campo(nome) {
    return {
      id: nome,
      name: nome,
      value: dados[nome],
      onChange: (e) => setDados({ ...dados, [nome]: e.target.value }),
      className: `form-control ${erros[nome] ? 'is-invalid' : ''}`,
    }
  }

  function Erro({ nome }) {
    return erros[nome] ? <div className="invalid-feedback">{[].concat(erros[nome]).join(' ')}</div> : null
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErros({})
    setEnviando(true)
    try {
      await api('auth/cadastro/', { method: 'POST', body: dados, semToken: true })
      navigate('/login', { state: { mensagem: 'Cadastro realizado. Entre com seu e-mail e senha.' } })
    } catch (err) {
      setErros(err.dados || { geral: err.message })
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <nav className="navbar sos-navbar navbar-dark mb-4">
        <div className="container">
          <span className="navbar-brand">USP SOS</span>
        </div>
      </nav>
      <div className="container">
        <div className="card cartao-login mx-auto">
          <div className="card-body p-4">
            <h1 className="h4 text-center mb-4">Criar Conta</h1>
            <Alerta>{erros.geral || erros.non_field_errors || erros.detail}</Alerta>
            <form onSubmit={handleSubmit} noValidate>
              <div className="mb-3">
                <label className="form-label" htmlFor="nome">Nome completo</label>
                <input {...campo('nome')} maxLength={150} required />
                <Erro nome="nome" />
              </div>
              <div className="mb-3">
                <label className="form-label" htmlFor="email">E-mail institucional (@usp.br)</label>
                <input {...campo('email')} type="email" required />
                <Erro nome="email" />
              </div>
              <div className="mb-3">
                <label className="form-label" htmlFor="senha">Senha (mínimo 8 caracteres)</label>
                <input {...campo('senha')} type="password" required />
                <Erro nome="senha" />
              </div>
              <div className="mb-3">
                <label className="form-label" htmlFor="confirmacao_senha">Confirmar senha</label>
                <input {...campo('confirmacao_senha')} type="password" required />
                <Erro nome="confirmacao_senha" />
              </div>
              <div className="mb-4">
                <label className="form-label" htmlFor="perfil">Tipo de perfil</label>
                <select {...campo('perfil')} className="form-select">
                  <option value="RELATOR">Relator</option>
                  <option value="TECNICO">Técnico</option>
                </select>
              </div>
              <div className="d-flex gap-2">
                <button className="btn btn-sos flex-fill" disabled={enviando}>Cadastrar</button>
                <Link className="btn btn-outline-sos flex-fill" to="/login">Cancelar</Link>
              </div>
            </form>
            <p className="text-center mt-3 mb-0">
              <Link to="/login">Já tem conta? Entrar</Link>
            </p>
          </div>
        </div>
      </div>
    </>
  )
}
