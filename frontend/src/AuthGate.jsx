import { useEffect, useState } from 'react'

const API = ''

async function authRequest(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    credentials: 'same-origin',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data.detail || 'Authentication request failed.')
  }

  return data
}

export default function AuthGate({ children }) {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true

    authRequest('/api/v1/auth/me')
      .then((data) => {
        if (active) setUser(data.user)
      })
      .catch(() => {
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setChecking(false)
      })

    return () => {
      active = false
    }
  }, [])

  async function handleLogin(event) {
    event.preventDefault()
    setError('')
    setSubmitting(true)

    try {
      const data = await authRequest('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      })

      setUser(data.user)
      setPassword('')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleLogout() {
    try {
      await authRequest('/api/v1/auth/logout', {
        method: 'POST',
      })
    } catch (err) {
      setError(err.message)
    } finally {
      setUser(null)
      setPassword('')
    }
  }

  const pageStyle = {
    minHeight: '100vh',
    display: 'grid',
    placeItems: 'center',
    background: '#f3f5f9',
    padding: '24px',
    fontFamily: 'Arial, sans-serif',
  }

  const cardStyle = {
    width: '100%',
    maxWidth: '400px',
    padding: '32px',
    borderRadius: '14px',
    background: '#fff',
    boxShadow: '0 12px 40px rgba(20, 30, 60, 0.10)',
  }

  if (checking) {
    return <div style={pageStyle}>Checking your PHOENIX session...</div>
  }

  if (!user) {
    return (
      <div style={pageStyle}>
        <form style={cardStyle} onSubmit={handleLogin}>
          <div style={{ color: '#6254d9', fontWeight: 800, letterSpacing: 2 }}>
            PHOENIX
          </div>

          <h1 style={{ marginBottom: 8 }}>Welcome back</h1>
          <p style={{ color: '#667085', marginBottom: 28 }}>
            Sign in to access your cloud platform.
          </p>

          <label htmlFor="phoenix-username">Username</label>
          <input
            id="phoenix-username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            required
            style={fieldStyle}
          />

          <label htmlFor="phoenix-password">Password</label>
          <input
            id="phoenix-password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
            style={fieldStyle}
          />

          {error && (
            <p role="alert" style={{ color: '#c62828' }}>{error}</p>
          )}

          <button
            type="submit"
            disabled={submitting}
            style={buttonStyle}
          >
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </div>
    )
  }

  return (
    <>
      <div style={{
        minHeight: 48,
        padding: '8px 20px',
        display: 'flex',
        justifyContent: 'flex-end',
        alignItems: 'center',
        gap: 14,
        background: '#172033',
        color: '#fff',
      }}>
        <span>Signed in as <strong>{user.username}</strong></span>
        <button type="button" onClick={handleLogout} style={logoutStyle}>
          Sign out
        </button>
      </div>
      {children}
    </>
  )
}

const fieldStyle = {
  display: 'block',
  width: '100%',
  boxSizing: 'border-box',
  padding: '12px',
  margin: '8px 0 20px',
  border: '1px solid #d0d5dd',
  borderRadius: '7px',
  fontSize: '15px',
}

const buttonStyle = {
  width: '100%',
  padding: '13px',
  border: 0,
  borderRadius: '7px',
  background: '#6254d9',
  color: '#fff',
  fontWeight: 700,
  cursor: 'pointer',
}

const logoutStyle = {
  padding: '8px 14px',
  border: '1px solid #667085',
  borderRadius: '6px',
  background: 'transparent',
  color: '#fff',
  cursor: 'pointer',
}
