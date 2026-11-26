// OCO001 - Abertura de Ocorrência (Relator)
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Alerta } from '../components/comum'

const TAMANHO_MAXIMO = 5 * 1024 * 1024

export default function NovaOcorrencia() {
  const navigate = useNavigate()
  const [locais, setLocais] = useState([])
  const [categorias, setCategorias] = useState([])
  const [local, setLocal] = useState('')
  const [categoria, setCategoria] = useState('')
  const [descricao, setDescricao] = useState('')
  const [foto, setFoto] = useState(null)
  const [previa, setPrevia] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    api('locais/').then(setLocais)
    api('categorias/').then(setCategorias)
  }, [])

  function escolherFoto(e) {
    const arquivo = e.target.files[0]
    setErro('')
    if (!arquivo) {
      setFoto(null)
      setPrevia('')
      return
    }
    if (!['image/jpeg', 'image/png'].includes(arquivo.type) || arquivo.size > TAMANHO_MAXIMO) {
      setErro('A foto deve ser jpg ou png, com até 5 MB.')
      e.target.value = ''
      return
    }
    setFoto(arquivo)
    setPrevia(URL.createObjectURL(arquivo))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErro('')
    setEnviando(true)
    const form = new FormData()
    form.append('local', local)
    form.append('categoria', categoria)
    form.append('descricao', descricao)
    if (foto) form.append('foto', foto)
    try {
      const criada = await api('ocorrencias/', { method: 'POST', form })
      navigate('/ocorrencias', { state: { protocolo: criada.protocolo, criada: criada.id } })
    } catch (err) {
      setErro(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <h1 className="h3 mb-3">Abrir Nova Ocorrência</h1>
      <div className="card">
        <div className="card-body">
          <Alerta>{erro}</Alerta>
          <form onSubmit={handleSubmit}>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="form-label" htmlFor="local">Local / Prédio</label>
                <select id="local" className="form-select" required value={local}
                  onChange={(e) => setLocal(e.target.value)}>
                  <option value="">Selecione...</option>
                  {locais.map((l) => <option key={l.id} value={l.id}>{l.nome}</option>)}
                </select>
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="categoria">Categoria do Problema</label>
                <select id="categoria" className="form-select" required value={categoria}
                  onChange={(e) => setCategoria(e.target.value)}>
                  <option value="">Selecione...</option>
                  {categorias.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
                </select>
              </div>
              <div className="col-12">
                <label className="form-label" htmlFor="descricao">Descrição</label>
                <textarea id="descricao" className="form-control" rows={4} maxLength={500}
                  required value={descricao} onChange={(e) => setDescricao(e.target.value)} />
                <div className="form-text text-end">{descricao.length}/500 caracteres</div>
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="foto">Foto (opcional, jpg/png até 5 MB)</label>
                <input id="foto" type="file" className="form-control" accept="image/jpeg,image/png"
                  onChange={escolherFoto} />
                {previa && <img className="foto-miniatura mt-2" src={previa} alt="Prévia da foto" />}
              </div>
              <div className="col-md-6 d-flex align-items-end justify-content-end gap-2">
                <Link className="btn btn-outline-sos" to="/ocorrencias">Cancelar</Link>
                <button className="btn btn-sos px-4" disabled={enviando}>
                  {enviando ? 'Enviando...' : 'Enviar'}
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}
