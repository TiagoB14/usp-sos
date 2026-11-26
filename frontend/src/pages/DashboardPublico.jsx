// BI002 - Visualização do Dashboard de Indicadores (acesso anônimo).
// Única tela disponível sem login; a API bloqueia todas as outras.
import { Link } from 'react-router-dom'
import Indicadores from '../components/Indicadores'

export default function DashboardPublico() {
  return (
    <>
      <nav className="navbar sos-navbar navbar-dark mb-3">
        <div className="container">
          <span className="navbar-brand">USP SOS</span>
          <span className="navbar-text text-light d-none d-md-inline">Dashboard Público</span>
          <Link className="btn btn-sm btn-outline-light" to="/login">Entrar</Link>
        </div>
      </nav>
      <main className="container pb-5">
        <div className="alert alert-warning py-2">
          Você está navegando sem login: acesso restrito às estatísticas públicas.
        </div>
        <Indicadores />
      </main>
    </>
  )
}
