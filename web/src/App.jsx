import { Link, Route, Routes, useParams } from 'react-router-dom'
import { useState } from 'react'
import { createSecret, revealSecret, revokeSecret } from './api'

function formatDateTime(value) {
  const date = new Date(value)
  const datePart = new Intl.DateTimeFormat('pt-BR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  }).format(date)
  const timePart = new Intl.DateTimeFormat('pt-BR', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  }).format(date)

  return `${datePart} às ${timePart}`
}

function EyeIcon() {
  return (
    <svg className="eye-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M1.5 12s3.8-6.5 10.5-6.5S22.5 12 22.5 12s-3.8 6.5-10.5 6.5S1.5 12 1.5 12Z" stroke="currentColor" strokeWidth="1.8" />
      <circle cx="12" cy="12" r="3.1" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  )
}

function CopyIcon() {
  return (
    <svg className="copy-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="9" y="9" width="11" height="11" rx="2" stroke="currentColor" strokeWidth="1.8" />
      <path d="M6 15H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v1" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  )
}

function EyeToggleIcon({ visible }) {
  return (
    <svg className="copy-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M1.5 12s3.8-6.5 10.5-6.5S22.5 12 22.5 12s-3.8 6.5-10.5 6.5S1.5 12 1.5 12Z" stroke="currentColor" strokeWidth="1.8" />
      <circle cx="12" cy="12" r="3.1" stroke="currentColor" strokeWidth="1.8" />
      {!visible && <path d="M4 20 20 4" stroke="currentColor" strokeWidth="1.8" />}
    </svg>
  )
}

function fallbackCopyText(text) {
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.focus()
  textarea.select()
  const copied = document.execCommand('copy')
  document.body.removeChild(textarea)
  return copied
}

function sanitizeTimePart(value) {
  return value.replace(/\D/g, '').slice(0, 2)
}

function normalizeTimePart(value, maxValue) {
  const numeric = Number.parseInt(value, 10)
  if (Number.isNaN(numeric) || numeric < 0) return '00'
  const normalized = Math.min(maxValue, numeric)
  return String(normalized).padStart(2, '0')
}

function CreatePage() {
  const [manualPassword, setManualPassword] = useState('')
  const [useGenerator, setUseGenerator] = useState(true)
  const [maxViews, setMaxViews] = useState(2)
  const [ttlDays, setTtlDays] = useState(1)
  const [ttlHours, setTtlHours] = useState('00')
  const [ttlMinutes, setTtlMinutes] = useState('00')
  const [ttlSeconds, setTtlSeconds] = useState('00')
  const [length, setLength] = useState(16)
  const [includeUppercase, setIncludeUppercase] = useState(true)
  const [includeLowercase, setIncludeLowercase] = useState(true)
  const [includeDigits, setIncludeDigits] = useState(true)
  const [includeSymbols, setIncludeSymbols] = useState(true)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setResult(null)
    setLoading(true)

    try {
      const hours = Number.parseInt(ttlHours || '0', 10) || 0
      const minutes = Number.parseInt(ttlMinutes || '0', 10) || 0
      const seconds = Number.parseInt(ttlSeconds || '0', 10) || 0
      const totalSeconds = (Number(ttlDays) * 24 * 3600) + (hours * 3600) + (minutes * 60) + seconds
      if (totalSeconds < 60) {
        setError('Defina pelo menos 1 minuto de validade.')
        setLoading(false)
        return
      }
      if (totalSeconds > 60 * 60 * 24 * 365) {
        setError('A validade maxima e de 365 dias.')
        setLoading(false)
        return
      }

      const payload = {
        max_views: Number(maxViews),
        ttl_seconds: totalSeconds
      }

      if (useGenerator) {
        payload.generate = {
          length: Number(length),
          include_uppercase: includeUppercase,
          include_lowercase: includeLowercase,
          include_digits: includeDigits,
          include_symbols: includeSymbols
        }
      } else {
        payload.password = manualPassword
      }

      const data = await createSecret(payload)
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="card">
      <header className="hero">
        <p className="eyebrow">Secure Password Share</p>
        <h1>Compartilhar senha com segurança</h1>
        <p className="lead">Defina validade, número de visualizações e gere uma URL única para o cliente.</p>
      </header>

      <form onSubmit={onSubmit}>
        <div className="mode-toggle">
          <button type="button" onClick={() => setUseGenerator(true)} className={useGenerator ? 'active' : ''}>
            Gerar senha
          </button>
          <button type="button" onClick={() => setUseGenerator(false)} className={!useGenerator ? 'active' : ''}>
            Digitar senha
          </button>
        </div>

        {useGenerator ? (
          <div className="grid panel">
            <label>
              Tamanho
              <input type="number" min="8" max="100" value={length} onChange={(e) => setLength(e.target.value)} />
            </label>
            <div className="check-grid">
              <label className="check-item"><input type="checkbox" checked={includeUppercase} onChange={(e) => setIncludeUppercase(e.target.checked)} /> Maiúsculas</label>
              <label className="check-item"><input type="checkbox" checked={includeLowercase} onChange={(e) => setIncludeLowercase(e.target.checked)} /> Minúsculas</label>
              <label className="check-item"><input type="checkbox" checked={includeDigits} onChange={(e) => setIncludeDigits(e.target.checked)} /> Números</label>
              <label className="check-item"><input type="checkbox" checked={includeSymbols} onChange={(e) => setIncludeSymbols(e.target.checked)} /> Símbolos</label>
            </div>
          </div>
        ) : (
          <div className="panel">
            <label>
              Senha
              <input
                type="text"
                value={manualPassword}
                onChange={(e) => setManualPassword(e.target.value)}
                placeholder="Digite a senha para compartilhar"
                maxLength={100}
                required
              />
              <span className="char-counter">{manualPassword.length}/100</span>
            </label>
          </div>
        )}

        <div className="grid two-cols">
          <label>
            Máximo de visualizações
            <input type="number" min="1" max="50" value={maxViews} onChange={(e) => setMaxViews(e.target.value)} required />
          </label>
          <label>
            Validade (dias)
            <input
              type="number"
              min="0"
              max="365"
              value={ttlDays}
              onChange={(e) => {
                const raw = Number(e.target.value)
                if (Number.isNaN(raw)) return
                const normalized = Math.max(0, Math.min(365, Math.trunc(raw)))
                setTtlDays(normalized)
              }}
              required
            />
          </label>
          <label>
            Validade adicional em Horas (HH:MM:SS)
            <div className="time-input-group" role="group" aria-label="Validade adicional em horas minutos e segundos">
              <input
                type="text"
                inputMode="numeric"
                maxLength={2}
                placeholder="HH"
                value={ttlHours}
                onChange={(e) => setTtlHours(sanitizeTimePart(e.target.value))}
                onBlur={() => setTtlHours((prev) => normalizeTimePart(prev, 23))}
                aria-label="Horas"
              />
              <span className="time-separator">:</span>
              <input
                type="text"
                inputMode="numeric"
                maxLength={2}
                placeholder="MM"
                value={ttlMinutes}
                onChange={(e) => setTtlMinutes(sanitizeTimePart(e.target.value))}
                onBlur={() => setTtlMinutes((prev) => normalizeTimePart(prev, 59))}
                aria-label="Minutos"
              />
              <span className="time-separator">:</span>
              <input
                type="text"
                inputMode="numeric"
                maxLength={2}
                placeholder="SS"
                value={ttlSeconds}
                onChange={(e) => setTtlSeconds(sanitizeTimePart(e.target.value))}
                onBlur={() => setTtlSeconds((prev) => normalizeTimePart(prev, 59))}
                aria-label="Segundos"
              />
            </div>
          </label>
        </div>

        <button type="submit" disabled={loading}>{loading ? 'Criando...' : 'Criar URL segura'}</button>
      </form>

      {error && <p className="error">{error}</p>}

      {result && (
        <div className="result">
          <strong>URL gerada:</strong>
          <a className="url-link" href={result.url} target="_blank" rel="noreferrer">{result.url}</a>
          <p>Expira em: {formatDateTime(result.expires_at)}</p>
          <p>Máximo de views: {result.max_views}</p>
        </div>
      )}
    </section>
  )
}

function ViewPage() {
  const { token } = useParams()
  const [password, setPassword] = useState('')
  const [isPasswordVisible, setIsPasswordVisible] = useState(false)
  const [viewsRemaining, setViewsRemaining] = useState(null)
  const [expiresAt, setExpiresAt] = useState('')
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [showRevokeConfirm, setShowRevokeConfirm] = useState(false)

  const onReveal = async () => {
    setLoading(true)
    setError('')
    setPassword('')
    setViewsRemaining(null)
    setExpiresAt('')
    setCopied(false)
    setIsPasswordVisible(false)

    try {
      const data = await revealSecret(token)
      setPassword(data.password)
      setViewsRemaining(data.views_remaining)
      setExpiresAt(formatDateTime(data.expires_at))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const onCopyPassword = async () => {
    if (!password) return

    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(password)
      } else {
        const copiedWithFallback = fallbackCopyText(password)
        if (!copiedWithFallback) {
          throw new Error('fallback-copy-failed')
        }
      }
      setCopied(true)
      setError('')
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      setError('Nao foi possivel copiar automaticamente.')
    }
  }

  const onConfirmRevoke = async () => {
    setRevoking(true)
    setError('')
    try {
      await revokeSecret(token)
      setPassword('')
      setViewsRemaining(null)
      setExpiresAt('')
      setCopied(false)
      setIsPasswordVisible(false)
      setShowRevokeConfirm(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setRevoking(false)
    }
  }
  
  return (
    <section className="card view-card">
      <header className="hero compact">
        <p className="eyebrow">Secure Password Share</p>
      </header>
      <h1>Visualização de senha</h1>
      <p className="lead">Por segurança, a senha só fica disponível conforme os limites definidos.</p>
      <div className="view-actions">
        <button onClick={onReveal} disabled={loading}>{loading ? 'Carregando...' : 'Visualizar senha'}</button>
      </div>

      <div className="view-banner">
        <EyeIcon />
        <div>
          <strong>Visualização protegida</strong>
          <p>Esta senha pode ser exibida por tempo e quantidade limitados.</p>
        </div>
      </div>
      {password && (
        <div className={`password-wrap ${copied ? 'copied' : ''}`}>
          <p className={`password ${isPasswordVisible ? '' : 'masked'}`}>{password}</p>
          <div className="password-actions">
            <button
              type="button"
              className="copy-btn reveal-btn"
              onClick={() => setIsPasswordVisible((current) => !current)}
              aria-pressed={isPasswordVisible}
            >
              <EyeToggleIcon visible={isPasswordVisible} />
              {isPasswordVisible ? 'Ocultar' : 'Revelar'}
            </button>
            <button type="button" className="copy-btn" onClick={onCopyPassword}>
              <CopyIcon />
              {copied ? 'Copiado' : 'Copiar'}
            </button>
          </div>
        </div>
      )}
      {(viewsRemaining !== null || expiresAt) && (
        <div className="meta-grid">
          {viewsRemaining !== null && (
            <div className="meta-item">
              <span className="meta-label">Views restantes</span>
              <strong>{viewsRemaining}</strong>
            </div>
          )}
          {expiresAt && (
            <div className="meta-item">
              <span className="meta-label">Expira em</span>
              <strong>{expiresAt}</strong>
            </div>
          )}
        </div>
      )}
      {error && <p className="error">{error}</p>}
      <div className="footer-actions">
        <button type="button" className="action-btn action-btn-danger" onClick={() => setShowRevokeConfirm(true)} disabled={revoking || !password}>
          {revoking ? 'Revogando...' : 'Revogar senha'}
        </button>
        <Link className="action-btn action-btn-primary" to="/">Criar nova URL</Link>
      </div>
      {showRevokeConfirm && (
        <div className="modal-overlay" role="dialog" aria-modal="true" aria-labelledby="revoke-title">
          <div className="modal-card">
            <h2 id="revoke-title">Revogar senha?</h2>
            <p>Essa ação remove a senha imediatamente e o link deixa de funcionar.</p>
            <div className="modal-actions">
              <button type="button" className="action-btn action-btn-ghost" onClick={() => setShowRevokeConfirm(false)} disabled={revoking}>
                Cancelar
              </button>
              <button type="button" className="action-btn action-btn-danger" onClick={onConfirmRevoke} disabled={revoking}>
                {revoking ? 'Revogando...' : 'Confirmar revogação'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}

export default function App() {
  return (
    <main className="container">
      <Routes>
        <Route path="/" element={<CreatePage />} />
        <Route path="/view/:token" element={<ViewPage />} />
      </Routes>
    </main>
  )
}
