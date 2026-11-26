// BI001 - Visualização do Dashboard de Indicadores (usuário autenticado, qualquer perfil)
import Indicadores from '../components/Indicadores'

export default function Dashboard() {
  return (
    <>
      <h1 className="h3 mb-3">Dashboard</h1>
      <Indicadores />
    </>
  )
}
