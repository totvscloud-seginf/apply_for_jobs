const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export async function createSecret(payload) {
  const response = await fetch(`${API_BASE}/api/secrets`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || 'Falha ao criar segredo.')
  }

  return response.json()
}

export async function revealSecret(token) {
  const response = await fetch(`${API_BASE}/api/secrets/${token}`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || 'Senha indisponível.')
  }

  return response.json()
}

export async function revokeSecret(token) {
  const response = await fetch(`${API_BASE}/api/secrets/${token}`, {
    method: 'DELETE'
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || 'Nao foi possivel revogar a senha.')
  }

  return response.json()
}
