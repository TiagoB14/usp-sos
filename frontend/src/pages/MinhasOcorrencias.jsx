// OCO002 - Acompanhamento de Ocorrência (Relator)
import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, formatarData } from '../api'
import { Alerta, Carregando, DetalheOcorrencia, FiltroStatus, StatusBadge } from '../components/comum'

export default function MinhasOcorrencias() {
  const location = useLocation()
  const [status, setStatus] = useState('')
  const [ocorrencias, setOcorrencias] = useState(null)
  const [selecionada, setSelecionada] = useState(location.state?.criada ?? null)
  const [erro, setErro] = useState('')

  useEffect(() => {
    setOcorrencias(null)
    api(`ocorrencias/${status ? `?status=${encodeURIComponent(status)}` : ''}`)
      .then(setOcorrencias)
      .catch((e) => setErro(e.message))
  }, [status])

  const detalhe = ocorrencias?.find((o) => o.id === selecionada)

  return (
    <>
      <div className="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
        <h1 className="h3 mb-0">Minhas Ocorrências</h1>
        <div className="d-flex gap-2 align-items-center">
          <FiltroStatus valor={status} onChange={setStatus}
            opcoes={['Aberta', 'Em Triagem', 'Em Andamento', 'Pendente', 'Resolvida', 'Cancelada']} />
          <Link className="btn btn-sos btn-sm text-nowrap" to="/ocorrencias/nova">
            Abrir nova ocorrência
          </Link>
        </div>
      </div>
      <Alerta tipo="success">
        {location.state?.protocolo && `Ocorrência registrada. Protocolo: ${location.state.protocolo}.`}
      </Alerta>
      <Alerta>{erro}</Alerta>

      {!ocorrencias ? <Carregando /> : ocorrencias.length === 0 ? (
        <p className="text-muted">Nenhuma ocorrência encontrada.</p>
      ) : (
        <div className="card mb-4">
          <div className="table-responsive">
            <table className="table table-hover tabela-clicavel mb-0">
              <thead className="table-light">
                <tr><th>Protocolo</th><th>Local</th><th>Categoria</th><th>Status</th><th>Data</th></tr>
              </thead>
              <tbody>
                {ocorrencias.map((o) => (
                  <tr key={o.id} onClick={() => setSelecionada(o.id)}
                    className={o.id === selecionada ? 'selecionada' : ''}>
                    <td>{o.protocolo}</td>
                    <td>{o.local.nome}</td>
                    <td>{o.categoria.nome}</td>
                    <td><StatusBadge status={o.status} /></td>
                    <td>{formatarData(o.data_abertura, false)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {detalhe ? <DetalheOcorrencia ocorrencia={detalhe} /> : ocorrencias?.length > 0 && (
        <p className="text-muted small">Selecione uma ocorrência para ver os detalhes.</p>
      )}
    </>
  )
}
