// Notificações das ocorrências do usuário (OCO003 a OCO005 avisam relator, técnicos e Administração).
import { useEffect, useState } from 'react'
import { api, formatarData } from '../api'
import { Alerta, Carregando } from '../components/comum'

export default function Notificacoes() {
  const [notificacoes, setNotificacoes] = useState(null)
  const [erro, setErro] = useState('')

  useEffect(() => {
    api('notificacoes/').then(setNotificacoes).catch((e) => setErro(e.message))
  }, [])

  return (
    <>
      <h1 className="h3 mb-3">Notificações</h1>
      <Alerta>{erro}</Alerta>
      {!notificacoes ? <Carregando /> : notificacoes.length === 0 ? (
        <p className="text-muted">Nenhuma notificação.</p>
      ) : (
        <div className="card">
          <ul className="list-group list-group-flush">
            {notificacoes.map((n) => (
              <li key={n.id} className="list-group-item d-flex justify-content-between gap-3">
                <span>{n.mensagem}</span>
                <span className="text-muted small text-nowrap">{formatarData(n.data_hora)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  )
}
