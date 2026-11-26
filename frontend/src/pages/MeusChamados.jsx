// OCO006 - Acompanhamento de Chamados Alocados (Técnico)
import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, formatarData } from '../api'
import { useAuth } from '../auth'
import { Alerta, Carregando, DetalheOcorrencia, FiltroStatus, StatusBadge } from '../components/comum'

export default function MeusChamados() {
  const { usuario } = useAuth()
  const location = useLocation()
  const [status, setStatus] = useState('')
  const [chamados, setChamados] = useState(null)
  const [selecionado, setSelecionado] = useState(null)
  const [erro, setErro] = useState('')

  useEffect(() => {
    setChamados(null)
    api(`ocorrencias/${status ? `?status=${encodeURIComponent(status)}` : ''}`)
      .then(setChamados)
      .catch((e) => setErro(e.message))
  }, [status])

  const dataAlocacao = (o) => o.tecnicos.find((t) => t.id === usuario.id)?.data_alocacao
  const detalhe = chamados?.find((o) => o.id === selecionado)

  return (
    <>
      <div className="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
        <h1 className="h3 mb-0">Meus Chamados Alocados</h1>
        <FiltroStatus valor={status} onChange={setStatus} opcoes={['Em Andamento', 'Pendente', 'Resolvida']} />
      </div>
      <Alerta tipo="success">{location.state?.mensagem}</Alerta>
      <Alerta>{erro}</Alerta>

      {!chamados ? <Carregando /> : chamados.length === 0 ? (
        <p className="text-muted">Nenhum chamado alocado a você.</p>
      ) : (
        <div className="card mb-4">
          <div className="table-responsive" style={{ maxHeight: 380 }}>
            <table className="table table-hover tabela-clicavel mb-0">
              <thead className="table-light sticky-top">
                <tr><th>Protocolo</th><th>Local</th><th>Categoria</th><th>Status</th><th>Data alocação</th></tr>
              </thead>
              <tbody>
                {chamados.map((o) => (
                  <tr key={o.id} onClick={() => setSelecionado(o.id)}
                    className={o.id === selecionado ? 'selecionada' : ''}>
                    <td>{o.protocolo}</td>
                    <td>{o.local.nome}</td>
                    <td>{o.categoria.nome}</td>
                    <td><StatusBadge status={o.status} /></td>
                    <td>{formatarData(dataAlocacao(o), false)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {detalhe && (
        <DetalheOcorrencia ocorrencia={detalhe}>
          {['Em Andamento', 'Pendente'].includes(detalhe.status) && (
            <div className="border-top mt-3 pt-3 text-end">
              <Link className="btn btn-sos" to={`/chamados/${detalhe.id}/resolver`}>
                Registrar resolução
              </Link>
            </div>
          )}
        </DetalheOcorrencia>
      )}
    </>
  )
}
