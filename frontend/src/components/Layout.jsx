// Cabeçalho com o menu de cada perfil.
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

const MENU = {
  RELATOR: [
    ['/ocorrencias', 'Minhas Ocorrências'],
    ['/ocorrencias/nova', 'Abrir Ocorrência'],
  ],
  ADMINISTRACAO: [['/fila', 'Fila de Chamados']],
  TECNICO: [['/chamados', 'Meus Chamados Alocados']],
}

export default function Layout() {
  const { usuario, sair } = useAuth()
  const navigate = useNavigate()

  async function handleSair() {
    await sair()
    navigate('/login')
  }

  return (
    <>
      <nav className="navbar navbar-expand sos-navbar navbar-dark mb-4">
        <div className="container flex-wrap gap-2">
          <NavLink className="navbar-brand" to="/">
            USP SOS
          </NavLink>
          <ul className="navbar-nav me-auto flex-wrap">
            {MENU[usuario.perfil].map(([para, rotulo]) => (
              <li className="nav-item" key={para}>
                <NavLink className="nav-link" to={para} end>
                  {rotulo}
                </NavLink>
              </li>
            ))}
            <li className="nav-item">
              <NavLink className="nav-link" to="/dashboard">
                Dashboard
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/notificacoes">
                Notificações
              </NavLink>
            </li>
          </ul>
          <span className="navbar-text text-light small me-2">
            {usuario.nome} · {usuario.perfil_display}
          </span>
          <button className="btn btn-sm btn-outline-light" onClick={handleSair}>
            Sair
          </button>
        </div>
      </nav>
      <main className="container pb-5">
        <Outlet />
      </main>
    </>
  )
}
