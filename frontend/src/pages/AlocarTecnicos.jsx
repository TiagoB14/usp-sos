// OCO004 - Alocação de Técnicos à Ocorrência (Administração): relação n×n
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Alerta, Carregando } from '../components/comum'

export default function AlocarTecnicos() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ocorrencia, setOcorrencia] = useState(null)
  const [tecnicos, setTecnicos] = useState(null)
  const [escolhidos, setEscolhidos] = useState([])
  const [erro, setErro] = useState('')

  useEffect(() => {
    api(`ocorrencias/${id}/`).then(setOcorrencia).catch((e) => setErro(e.message))
    api('tecnicos/').then(setTecnicos).catch((e) => setErro(e.message))
  }, [id])

  if (erro && !ocorrencia) return <Alerta>{erro}</Alerta>
  if (!ocorrencia || !tecnicos) return <Carregando />

  const jaAlocados = ocorrencia.tecnicos.map((t) => t.id)

  function alternar(tecnicoId) {
    setEscolhidos((atual) =>
      atual.includes(tecnicoId) ? atual.filter((t) => t !== tecnicoId) : [...atual, tecnicoId],
    )
  }

  async function confirmar() {
    setErro('')
    try {
      await api(`ocorrencias/${id}/alocar/`, { method: 'POST', body: { tecnicos: escolhidos } })
      navigate('/fila')
    } catch (e) {
      setErro(e.message)
    }
  }

  return (
    <>
      <h1 className="h3 mb-1">Alocar Técnico(s) - {ocorrencia.protocolo}</h1>
      <p className="text-muted">
        {ocorrencia.local.nome} · {ocorrencia.categoria.nome} · {ocorrencia.descricao}
      </p>
      <div className="card">
        <div className="card-body">
          <h2 className="h6">Técnicos disponíveis</h2>
          <Alerta>{erro}</Alerta>
          <ul className="list-group list-group-flush mb-3">
            {tecnicos.map((t) => {
              const alocado = jaAlocados.includes(t.id)
              return (
                <li key={t.id} className="list-group-item px-0">
                  <div className="form-check">
                    <input className="form-check-input" type="checkbox" id={`tec-${t.id}`}
                      checked={alocado || escolhidos.includes(t.id)} disabled={alocado}
                      onChange={() => alternar(t.id)} />
                    <label className="form-check-label" htmlFor={`tec-${t.id}`}>
                      <b>{t.nome}</b>
                      <span className="d-block small text-muted">
                        {alocado ? 'Já alocado(a) nesta ocorrência · ' : ''}
                        Carga atual: {t.carga_atual} {t.carga_atual === 1 ? 'chamado' : 'chamados'}
                      </span>
                    </label>
                  </div>
                </li>
              )
            })}
          </ul>
          <div className="d-flex justify-content-end gap-2">
            <Link className="btn btn-outline-sos" to="/fila">Voltar</Link>
            <button className="btn btn-sos" disabled={escolhidos.length === 0} onClick={confirmar}>
              Confirmar alocação
            </button>
          </div>
        </div>
      </div>
    </>
  )
}
