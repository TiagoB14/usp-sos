// Componentes pequenos reaproveitados pelas telas.
import { formatarData } from '../api'

const CORES_STATUS = {
  Aberta: 'secondary',
  'Em Triagem': 'info',
  'Em Andamento': 'primary',
  Pendente: 'warning',
  Resolvida: 'success',
  Cancelada: 'dark',
}

export function StatusBadge({ status }) {
  return <span className={`badge text-bg-${CORES_STATUS[status] || 'secondary'}`}>{status}</span>
}

export function Alerta({ tipo = 'danger', children }) {
  if (!children) return null
  return <div className={`alert alert-${tipo} py-2`}>{children}</div>
}

export function Carregando() {
  return <p className="text-muted">Carregando...</p>
}

export function FiltroStatus({ valor, onChange, opcoes }) {
  return (
    <div className="d-flex align-items-center gap-2">
      <label className="form-label mb-0 small text-muted text-nowrap" htmlFor="filtro-status">
        Filtrar por status
      </label>
      <select
        id="filtro-status"
        className="form-select form-select-sm"
        value={valor}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">Todos</option>
        {opcoes.map((opcao) => (
          <option key={opcao}>{opcao}</option>
        ))}
      </select>
    </div>
  )
}

// Detalhes de uma ocorrência: usado pelo Relator (OCO002), pela Administração (OCO003)
// e pelo Técnico (OCO006).
export function DetalheOcorrencia({ ocorrencia, children }) {
  const o = ocorrencia
  return (
    <div className="card">
      <div className="card-body">
        <div className="d-flex justify-content-between align-items-start flex-wrap gap-2">
          <h2 className="h5 mb-1">Detalhes - {o.protocolo}</h2>
          <StatusBadge status={o.status} />
        </div>
        <p className="text-muted mb-3">
          {o.local.nome} · {o.categoria.nome} · aberta por {o.relator}
        </p>
        <div className="row g-3">
          <div className="col-md-7">
            <p className="mb-2">{o.descricao}</p>
            <dl className="row small mb-0">
              <dt className="col-sm-5">Aberta em</dt>
              <dd className="col-sm-7">{formatarData(o.data_abertura)}</dd>
              <dt className="col-sm-5">Fechada em</dt>
              <dd className="col-sm-7">{formatarData(o.data_fechamento)}</dd>
              <dt className="col-sm-5">Setor responsável</dt>
              <dd className="col-sm-7">{o.categoria.setor_responsavel}</dd>
              <dt className="col-sm-5">Técnicos alocados</dt>
              <dd className="col-sm-7">
                {o.tecnicos.length ? o.tecnicos.map((t) => t.nome).join(', ') : '—'}
              </dd>
            </dl>
          </div>
          <div className="col-md-5">
            {o.foto ? (
              <img className="foto-miniatura" src={o.foto} alt="Foto enviada pelo relator" />
            ) : (
              <p className="small text-muted">Sem foto do relator.</p>
            )}
          </div>
        </div>

        {o.status === 'Resolvida' && (
          <div className="border-top mt-3 pt-3">
            <h3 className="h6">Resolução</h3>
            <p className="small mb-2">
              Por {o.tecnico_resolucao || '—'}: {o.relatorio_resolucao}
            </p>
            <div className="d-flex flex-wrap gap-2">
              {o.fotos_resolucao.map((f) => (
                <img key={f.id} className="foto-miniatura" src={f.arquivo} alt="Foto da resolução" />
              ))}
            </div>
          </div>
        )}
        {o.status === 'Cancelada' && (
          <div className="border-top mt-3 pt-3 small">
            <b>Justificativa do cancelamento:</b> {o.justificativa_cancelamento}
          </div>
        )}
        {children}
      </div>
    </div>
  )
}
