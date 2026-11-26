// LOG001 - Login
import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { TELA_INICIAL, useAuth } from '../auth'
import { Alerta } from '../components/comum'

export default function Login() {
  const { usuario, entrar } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={TELA_INICIAL[usuario.perfil]} replace />

  async function handleSubmit(e) {
    e.preventDefault()
    setErro('')
    setEnviando(true)
    try {
      const logado = await entrar(email, senha)
      navigate(TELA_INICIAL[logado.perfil])
    } catch (err) {
      setErro(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <nav className="navbar sos-navbar navbar-dark mb-5">
        <div className="container">
          <span className="navbar-brand">USP SOS</span>
        </div>
      </nav>
      <div className="container">
        <div className="card cartao-login mx-auto">
          <div className="card-body p-4">
            <h1 className="h4 text-center mb-4">Entrar</h1>
            <Alerta tipo="success">{location.state?.mensagem}</Alerta>
            <Alerta>{erro}</Alerta>
            <form onSubmit={handleSubmit}>
              <div className="mb-3">
                <label className="form-label" htmlFor="email">E-mail</label>
                <input id="email" type="email" className="form-control" required
                  value={email} onChange={(e) => setEmail(e.target.value)} />
              </div>
              <div className="mb-3">
                <label className="form-label" htmlFor="senha">Senha</label>
                <input id="senha" type="password" className="form-control" required
                  value={senha} onChange={(e) => setSenha(e.target.value)} />
              </div>
              <button className="btn btn-sos w-100" disabled={enviando}>
                {enviando ? 'Entrando...' : 'Entrar'}
              </button>
            </form>
            <div className="d-flex justify-content-between mt-3">
              <Link to="/cadastro">Cadastrar-se</Link>
              <Link to="/publico">Continuar sem login</Link>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
