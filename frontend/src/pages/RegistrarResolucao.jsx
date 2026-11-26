// OCO005 - Registro de Resolução (Técnico)
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, formatarData } from '../api'
import { Alerta, Carregando } from '../components/comum'

export default function RegistrarResolucao() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ocorrencia, setOcorrencia] = useState(null)
  const [relatorio, setRelatorio] = useState('')
  const [fotos, setFotos] = useState([])
  const [pendente, setPendente] = useState(false)
  const [motivo, setMotivo] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [agora] = useState(() => new Date())

  useEffect(() => {
    api(`ocorrencias/${id}/`).then(setOcorrencia).catch((e) => setErro(e.message))
  }, [id])

  if (erro && !ocorrencia) return <Alerta>{erro}</Alerta>
  if (!ocorrencia) return <Carregando />

  async function enviar(resultado) {
    setErro('')
    setEnviando(true)
    const form = new FormData()
    form.append('resultado', resultado)
    form.append('relatorio', relatorio)
    form.append('motivo', motivo)
    fotos.forEach((f) => form.append('fotos', f))
    try {
      const atualizada = await api(`ocorrencias/${id}/resolver/`, { method: 'POST', form })
      const mensagem = resultado === 'RESOLVIDA'
        ? `${atualizada.protocolo} marcada como resolvida. A Administração e o relator foram notificados.`
        : `${atualizada.protocolo} marcada como pendente.`
      navigate('/chamados', { state: { mensagem } })
    } catch (e) {
      setErro(e.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <h1 className="h3 mb-1">Registrar Resolução - {ocorrencia.protocolo}</h1>
      <p className="text-muted">
        {ocorrencia.local.nome} · {ocorrencia.categoria.nome} · {ocorrencia.descricao}
      </p>
      <div className="card">
        <div className="card-body">
          <Alerta>{erro}</Alerta>
          <div className="mb-3">
            <label className="form-label" htmlFor="relatorio">Relatório do serviço (até 1000 caracteres)</label>
            <textarea id="relatorio" className="form-control" rows={5} maxLength={1000}
              value={relatorio} onChange={(e) => setRelatorio(e.target.value)} />
            <div className="form-text text-end">{relatorio.length}/1000</div>
          </div>
          <div className="row g-3 mb-3">
            <div className="col-md-6">
              <label className="form-label" htmlFor="fotos">Foto(s) do resultado (opcional)</label>
              <input id="fotos" type="file" className="form-control" multiple accept="image/jpeg,image/png"
                onChange={(e) => setFotos([...e.target.files])} />
              {fotos.length > 0 && <div className="form-text">{fotos.length} foto(s) selecionada(s)</div>}
            </div>
            <div className="col-md-6">
              <label className="form-label" htmlFor="conclusao">Data/hora de conclusão (automático)</label>
              <input id="conclusao" className="form-control" disabled value={formatarData(agora)} />
            </div>
          </div>
          {pendente && (
            <div className="mb-3">
              <label className="form-label" htmlFor="motivo">Motivo da pendência</label>
              <input id="motivo" className="form-control" maxLength={200} value={motivo}
                placeholder="Ex.: aguardando peça de reposição" onChange={(e) => setMotivo(e.target.value)} />
            </div>
          )}
          <div className="d-flex flex-wrap gap-2">
            <button className="btn btn-sos" disabled={enviando || pendente} onClick={() => enviar('RESOLVIDA')}>
              Concluir (Resolvida)
            </button>
            {pendente ? (
              <button className="btn btn-warning" disabled={enviando} onClick={() => enviar('PENDENTE')}>
                Confirmar pendência
              </button>
            ) : (
              <button className="btn btn-outline-sos" onClick={() => setPendente(true)}>
                Marcar como pendente
              </button>
            )}
            <Link className="btn btn-link ms-auto" to="/chamados">Voltar</Link>
          </div>
        </div>
      </div>
    </>
  )
}
