// Só deixa passar usuários logados (e, se indicado, de um perfil específico).
import { Navigate, Outlet } from 'react-router-dom'
import { TELA_INICIAL, useAuth } from '../auth'

export default function RotaProtegida({ perfil }) {
  const { usuario } = useAuth()
  if (!usuario) return <Navigate to="/login" replace />
  if (perfil && usuario.perfil !== perfil) {
    return <Navigate to={TELA_INICIAL[usuario.perfil]} replace />
  }
  return <Outlet />
}
