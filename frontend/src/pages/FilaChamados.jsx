// OCO003 - Triagem e Atualização de Status (Administração)
// Também dá acesso ao OCO004 (alocar e remover técnicos).
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, formatarData } from '../api'
import { Alerta, Carregando, DetalheOcorrencia, StatusBadge } from '../components/comum'

const NOVOS_STATUS = ['Em Triagem', 'Em Andamento', 'Cancelada']
const ENCERRADOS = ['Resolvida', 'Cancelada']
const PODE_ALOCAR = ['Em Triagem', 'Em Andamento', 'Pendente']

function Filtro({ id, rotulo, valor, onChange, opcoes, primeira = 'Todos' }) {
  return (
    <div className="col-sm-4">
      <label className="form-label small text-muted mb-1" htmlFor={id}>{rotulo}</label>
      <select id={id} className="form-select form-select-sm" value={valor}
        onChange={(e) => onChange(e.target.value)}>
        <option value="">{primeira}</option>
        {opcoes.map(([v, r]) => <option key={v} value={v}>{r}</option>)}
      </select>
    </div>
  )
}

export default function FilaChamados() {
  const [filtros, setFiltros] = useState({ local: '', categoria: '', status: '' })
  const [locais, setLocais] = useState([])
  const [categorias, setCategorias] = useState([])
  const [ocorrencias, setOcorrencias] = useState(null)
  const [selecionada, setSelecionada] = useState(null)
  const [novoStatus, setNovoStatus] = useState('')
  const [justificativa, setJustificativa] = useState('')
  const [mensagem, setMensagem] = useState({})

  useEffect(() => {
    api('locais/').then(setLocais)
    api('categorias/').then(setCategorias)
  }, [])

  const carregar = useCallback(() => {
    // Sem status escolhido, a fila mostra só as ocorrências em aberto.
    const params = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v && v !== 'todos'))
    if (!filtros.status) params.set('abertas', '1')
    return api(`ocorrencias/?${params}`).then(setOcorrencias)
  }, [filtros])

  useEffect(() => {
    setOcorrencias(null)
    carregar().catch((e) => setMensagem({ erro: e.message }))
  }, [carregar])

  const detalhe = ocorrencias?.find((o) => o.id === selecionada)

  function selecionar(id) {
    setSelecionada(id)
    setNovoStatus('')
    setJustificativa('')
    setMensagem({})
  }

  async function salvarStatus() {
    setMensagem({})
    try {
      await api(`ocorrencias/${detalhe.id}/status/`, {
        method: 'POST', body: { status: novoStatus, justificativa },
      })
      await carregar()
      setNovoStatus('')
      setJustificativa('')
      setMensagem({ ok: `Status de ${detalhe.protocolo} atualizado. O relator foi notificado.` })
    } catch (e) {
      setMensagem({ erro: e.message })
    }
  }

  async function remover(tecnico) {
    setMensagem({})
    try {
      await api(`ocorrencias/${detalhe.id}/desalocar/`, { method: 'POST', body: { tecnico: tecnico.id } })
      await carregar()
      setMensagem({ ok: `${tecnico.nome} foi removido(a) da ocorrência.` })
    } catch (e) {
      setMensagem({ erro: e.message })
    }
  }

  return (
    <>
      <div className="d-flex justify-content-between align-items-end flex-wrap gap-2 mb-3">
        <h1 className="h3 mb-0">Fila de Chamados</h1>
        {ocorrencias && <span className="text-muted small">{ocorrencias.length} ocorrência(s)</span>}
      </div>
      <div className="row g-2 mb-3">
        <Filtro id="f-local" rotulo="Local" valor={filtros.local}
          onChange={(v) => setFiltros({ ...filtros, local: v })}
          opcoes={locais.map((l) => [l.id, l.nome])} />
        <Filtro id="f-categoria" rotulo="Categoria" valor={filtros.categoria}
          onChange={(v) => setFiltros({ ...filtros, categoria: v })}
          opcoes={categorias.map((c) => [c.id, c.nome])} />
        <Filtro id="f-status" rotulo="Status" valor={filtros.status} primeira="Em aberto"
          onChange={(v) => setFiltros({ ...filtros, status: v })}
          opcoes={[['todos', 'Todos'], ...['Aberta', 'Em Triagem', 'Em Andamento', 'Pendente', 'Resolvida', 'Cancelada'].map((s) => [s, s])]} />
      </div>

      <Alerta tipo="success">{mensagem.ok}</Alerta>
      <Alerta>{mensagem.erro}</Alerta>

      {!ocorrencias ? <Carregando /> : (
        <div className="card mb-4">
          <div className="table-responsive" style={{ maxHeight: 380 }}>
            <table className="table table-hover tabela-clicavel mb-0">
              <thead className="table-light sticky-top">
                <tr><th>Protocolo</th><th>Relator</th><th>Local</th><th>Categoria</th><th>Status</th><th>Data</th></tr>
              </thead>
              <tbody>
                {ocorrencias.map((o) => (
                  <tr key={o.id} onClick={() => selecionar(o.id)}
                    className={o.id === selecionada ? 'selecionada' : ''}>
                    <td>{o.protocolo}</td>
                    <td>{o.relator}</td>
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

      {detalhe && (
        <DetalheOcorrencia ocorrencia={detalhe}>
          {!ENCERRADOS.includes(detalhe.status) && (
            <div className="border-top mt-3 pt-3">
              <div className="row g-2 align-items-end">
                <div className="col-sm-4">
                  <label className="form-label small" htmlFor="novo-status">Alterar status</label>
                  <select id="novo-status" className="form-select" value={novoStatus}
                    onChange={(e) => setNovoStatus(e.target.value)}>
                    <option value="">Selecione...</option>
                    {NOVOS_STATUS.filter((s) => s !== detalhe.status).map((s) => <option key={s}>{s}</option>)}
                  </select>
                </div>
                <div className="col-sm-auto">
                  <button className="btn btn-sos" disabled={!novoStatus} onClick={salvarStatus}>Salvar</button>
                </div>
                <div className="col-sm-auto ms-sm-auto">
                  {PODE_ALOCAR.includes(detalhe.status) ? (
                    <Link className="btn btn-outline-sos" to={`/fila/${detalhe.id}/alocar`}>
                      Alocar técnico(s)
                    </Link>
                  ) : (
                    <span className="small text-muted">Passe para Em Triagem para alocar técnicos.</span>
                  )}
                </div>
              </div>
              {novoStatus === 'Cancelada' && (
                <div className="mt-2">
                  <label className="form-label small" htmlFor="justificativa">Justificativa (obrigatória)</label>
                  <textarea id="justificativa" className="form-control" rows={2} maxLength={500}
                    value={justificativa} onChange={(e) => setJustificativa(e.target.value)} />
                </div>
              )}
              {detalhe.tecnicos.length > 0 && (
                <ul className="list-group list-group-flush mt-3 small">
                  {detalhe.tecnicos.map((t) => (
                    <li key={t.id} className="list-group-item d-flex justify-content-between align-items-center px-0">
                      <span>{t.nome} · alocado(a) em {formatarData(t.data_alocacao)}</span>
                      <button className="btn btn-link btn-sm text-danger p-0" onClick={() => remover(t)}>
                        Remover
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </DetalheOcorrencia>
      )}
    </>
  )
}
