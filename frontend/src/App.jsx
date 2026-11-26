// Rotas das telas. Cada tela indica o caso de uso que implementa.
import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import RotaProtegida from './components/RotaProtegida'
import { TELA_INICIAL, useAuth } from './auth'
import Login from './pages/Login'
import Cadastro from './pages/Cadastro'
import MinhasOcorrencias from './pages/MinhasOcorrencias'
import NovaOcorrencia from './pages/NovaOcorrencia'
import FilaChamados from './pages/FilaChamados'
import AlocarTecnicos from './pages/AlocarTecnicos'
import MeusChamados from './pages/MeusChamados'
import RegistrarResolucao from './pages/RegistrarResolucao'
import Dashboard from './pages/Dashboard'
import DashboardPublico from './pages/DashboardPublico'
import Notificacoes from './pages/Notificacoes'

function Inicio() {
  const { usuario } = useAuth()
  return <Navigate to={usuario ? TELA_INICIAL[usuario.perfil] : '/login'} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Inicio />} />
      <Route path="/login" element={<Login />} />
      <Route path="/cadastro" element={<Cadastro />} />
      <Route path="/publico" element={<DashboardPublico />} />

      <Route element={<RotaProtegida />}>
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/notificacoes" element={<Notificacoes />} />
        </Route>
      </Route>
      <Route element={<RotaProtegida perfil="RELATOR" />}>
        <Route element={<Layout />}>
          <Route path="/ocorrencias" element={<MinhasOcorrencias />} />
          <Route path="/ocorrencias/nova" element={<NovaOcorrencia />} />
        </Route>
      </Route>
      <Route element={<RotaProtegida perfil="ADMINISTRACAO" />}>
        <Route element={<Layout />}>
          <Route path="/fila" element={<FilaChamados />} />
          <Route path="/fila/:id/alocar" element={<AlocarTecnicos />} />
        </Route>
      </Route>
      <Route element={<RotaProtegida perfil="TECNICO" />}>
        <Route element={<Layout />}>
          <Route path="/chamados" element={<MeusChamados />} />
          <Route path="/chamados/:id/resolver" element={<RegistrarResolucao />} />
        </Route>
      </Route>

      <Route path="*" element={<Inicio />} />
    </Routes>
  )
}
