// Totalizações da entidade multidimensional FATO_RESOLUCAO_OCORRENCIA.
// Usado pelo dashboard do usuário logado (BI001) e pelo dashboard público (BI002).
import { useEffect, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { api, formatarHoras } from '../api'
import { Alerta, Carregando } from './comum'

const CORES = ['#2a72a6', '#e0803c', '#3a9e6f', '#8a5cc2', '#c9a227', '#c0504d']
const AZUL = '#2a72a6'

function Cartao({ titulo, children }) {
  return (
    <div className="card h-100">
      <div className="card-body">
        <h2 className="h6 mb-3">{titulo}</h2>
        {children}
      </div>
    </div>
  )
}

function Numero({ rotulo, valor }) {
  return (
    <div className="col-6 col-lg">
      <div className="card h-100">
        <div className="card-body py-3">
          <div className="text-muted small">{rotulo}</div>
          <div className="indicador">{valor}</div>
        </div>
      </div>
    </div>
  )
}

export default function Indicadores() {
  const [locais, setLocais] = useState([])
  const [filtros, setFiltros] = useState({ inicio: '', fim: '', local: '' })
  const [dados, setDados] = useState(null)
  const [erro, setErro] = useState('')

  useEffect(() => {
    api('locais/').then(setLocais).catch(() => {})
  }, [])

  useEffect(() => {
    const params = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v))
    api(`dashboard/?${params}`).then(setDados).catch((e) => setErro(e.message))
  }, [filtros])

  const mudar = (campo) => (e) => setFiltros({ ...filtros, [campo]: e.target.value })

  if (erro) return <Alerta>{erro}</Alerta>
  if (!dados) return <Carregando />

  const { resumo, sazonalidade, cubo } = dados
  const linhasSazonalidade = sazonalidade.meses.map((mes, i) => {
    const linha = { mes }
    sazonalidade.series.forEach((s) => { linha[s.categoria] = s.valores[i] })
    return linha
  })
  const temposPorSetor = dados.tempo_medio_por_setor.map((s) => ({
    ...s, dias: Math.round((s.tempo_medio_horas / 24) * 10) / 10,
  }))

  return (
    <>
      <div className="row g-2 mb-3">
        <div className="col-6 col-md-3">
          <label className="form-label small text-muted mb-1" htmlFor="inicio">Abertas de</label>
          <input id="inicio" type="date" className="form-control form-control-sm"
            value={filtros.inicio} onChange={mudar('inicio')} />
        </div>
        <div className="col-6 col-md-3">
          <label className="form-label small text-muted mb-1" htmlFor="fim">até</label>
          <input id="fim" type="date" className="form-control form-control-sm"
            value={filtros.fim} onChange={mudar('fim')} />
        </div>
        <div className="col-md-4">
          <label className="form-label small text-muted mb-1" htmlFor="filtro-local">Local</label>
          <select id="filtro-local" className="form-select form-select-sm" value={filtros.local}
            onChange={mudar('local')}>
            <option value="">Todos</option>
            {locais.map((l) => <option key={l.id} value={l.id}>{l.nome}</option>)}
          </select>
        </div>
        <div className="col-md-2 d-flex align-items-end">
          <button className="btn btn-sm btn-outline-secondary w-100"
            onClick={() => setFiltros({ inicio: '', fim: '', local: '' })}>
            Limpar filtros
          </button>
        </div>
      </div>

      <div className="row g-3 mb-3">
        <Numero rotulo="Ocorrências" valor={resumo.total} />
        <Numero rotulo="Em aberto" valor={resumo.em_aberto} />
        <Numero rotulo="Resolvidas" valor={resumo.resolvidas} />
        <Numero rotulo="Canceladas" valor={resumo.canceladas} />
        <Numero rotulo="Tempo médio de resolução" valor={formatarHoras(resumo.tempo_medio_horas)} />
      </div>

      {resumo.total === 0 ? (
        <p className="text-muted">Nenhuma ocorrência no período e local escolhidos.</p>
      ) : (
        <>
          <div className="row g-3 mb-3">
            <div className="col-lg-6">
              <Cartao titulo="Ocorrências por prédio">
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={dados.por_local} layout="vertical" margin={{ left: 10, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} />
                    <YAxis type="category" dataKey="local" width={170} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v) => [v, 'Ocorrências']} />
                    <Bar dataKey="total" fill={AZUL} radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </Cartao>
            </div>
            <div className="col-lg-6">
              <Cartao titulo="Tempo médio de resolução por setor (dias)">
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={temposPorSetor} layout="vertical" margin={{ left: 10, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" />
                    <YAxis type="category" dataKey="setor" width={170} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v, _, item) => [
                      `${v.toLocaleString('pt-BR')} dias (${item.payload.resolvidas} resolvidas)`, 'Tempo médio',
                    ]} />
                    <Bar dataKey="dias" fill="#e0803c" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </Cartao>
            </div>
          </div>

          <div className="mb-3">
            <Cartao titulo="Sazonalidade das categorias ao longo do ano (ocorrências por mês de abertura)">
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={linhasSazonalidade} margin={{ right: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="mes" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Legend />
                  {sazonalidade.series.map((s, i) => (
                    <Line key={s.categoria} type="linear" dataKey={s.categoria}
                      stroke={CORES[i % CORES.length]} strokeWidth={2} dot={{ r: 3 }} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </Cartao>
          </div>

          <div className="row g-3">
            <div className="col-12">
              <Cartao titulo="Totais por local e categoria">
                <div className="table-responsive">
                  <table className="table table-sm cubo mb-0">
                    <thead>
                      <tr>
                        <th>Local</th>
                        {cubo.colunas.map((c) => <th key={c}>{c}</th>)}
                        <th className="total">Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {cubo.linhas.map((local, i) => (
                        <tr key={local}>
                          <td>{local}</td>
                          {cubo.valores[i].map((v, j) => <td key={j}>{v || ''}</td>)}
                          <td className="total">{cubo.total_linhas[i]}</td>
                        </tr>
                      ))}
                      <tr className="total">
                        <td className="total">Total</td>
                        {cubo.total_colunas.map((v, j) => <td key={j} className="total">{v}</td>)}
                        <td className="total">{cubo.total}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </Cartao>
            </div>
            <div className="col-md-6">
              <Cartao titulo="Ocorrências por status">
                <table className="table table-sm mb-0">
                  <tbody>
                    {dados.por_status.map((s) => (
                      <tr key={s.status}><td>{s.status}</td><td className="text-end">{s.total}</td></tr>
                    ))}
                  </tbody>
                </table>
              </Cartao>
            </div>
            <div className="col-md-6">
              <Cartao titulo="Ocorrências por semestre letivo">
                <table className="table table-sm mb-0">
                  <tbody>
                    {dados.por_semestre.map((s) => (
                      <tr key={s.semestre}><td>{s.semestre}</td><td className="text-end">{s.total}</td></tr>
                    ))}
                  </tbody>
                </table>
              </Cartao>
            </div>
          </div>
        </>
      )}
    </>
  )
}
