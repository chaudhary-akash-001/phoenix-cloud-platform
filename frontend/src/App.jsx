
import { useCallback, useEffect, useState } from 'react'
import './App.css'

const API = ''

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : JSON.stringify(data.detail || data)
    )
  }

  return data
}

function App() {
  const [deployments, setDeployments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [creating, setCreating] = useState(false)
  const [logs, setLogs] = useState(null)
  const [logsLoading, setLogsLoading] = useState(false)
  const [selectedLogApp, setSelectedLogApp] = useState('')

  const [form, setForm] = useState({
    name: '',
    image: '',
    replicas: 1,
    container_port: 8000,
  })

  const loadDeployments = useCallback(async () => {
    try {
      const data = await apiRequest('/api/v1/deployments')
      setDeployments(data.deployments || [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  // Initial API request and automatic refresh.
  useEffect(() => {
    let active = true

    const initialLoad = async () => {
      try {
        const data = await apiRequest('/api/v1/deployments')

        if (active) {
          setDeployments(data.deployments || [])
          setError('')
        }
      } catch (err) {
        if (active) {
          setError(err.message)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    initialLoad()

    const interval = setInterval(() => {
      if (active) {
        loadDeployments()
      }
    }, 10000)

    return () => {
      active = false
      clearInterval(interval)
    }
  }, [loadDeployments])

  const updateField = (event) => {
    const { name, value } = event.target

    setForm((current) => ({
      ...current,
      [name]:
        name === 'replicas' || name === 'container_port'
          ? Number(value)
          : value,
    }))
  }

  // Create a Kubernetes deployment.
  const createDeployment = async (event) => {
    event.preventDefault()
    setCreating(true)
    setError('')
    setMessage('')

    try {
      const result = await apiRequest('/api/v1/deployments', {
        method: 'POST',
        body: JSON.stringify(form),
      })

      setMessage(
        result.message ||
          `Deployment "${form.name}" submitted successfully.`
      )

      setForm({
        name: '',
        image: '',
        replicas: 1,
        container_port: 8000,
      })

      await loadDeployments()
    } catch (err) {
      setError(err.message)
    } finally {
      setCreating(false)
    }
  }

  // Change the number of replicas.
  const scaleDeployment = async (name, replicas) => {
    setError('')
    setMessage('')

    try {
      await apiRequest(`/api/v1/deployments/${name}/scale`, {
        method: 'PATCH',
        body: JSON.stringify({ replicas }),
      })

      setMessage(`${name} scaling request submitted.`)
      await loadDeployments()
    } catch (err) {
      setError(err.message)
    }
  }

  // Delete a deployment after confirmation.
  const deleteDeployment = async (name) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${name}"?`
    )

    if (!confirmed) return

    setError('')
    setMessage('')

    try {
      await apiRequest(`/api/v1/deployments/${name}`, {
        method: 'DELETE',
      })

      setMessage(`${name} deletion request submitted.`)
      await loadDeployments()

      if (selectedLogApp === name) {
        setSelectedLogApp('')
        setLogs(null)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  // Retrieve application logs.
  const showLogs = async (name) => {
    setSelectedLogApp(name)
    setLogs(null)
    setLogsLoading(true)
    setError('')

    try {
      const data = await apiRequest(
        `/api/v1/deployments/${name}/logs?tail_lines=100`
      )

      setLogs(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLogsLoading(false)
    }
  }

  const readyCount = deployments.filter(
    (item) => item.status === 'Ready'
  ).length

  const totalReplicas = deployments.reduce(
    (total, item) => total + (item.ready_replicas || 0),
    0
  )

  return (
    <div className="app-shell">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">P</div>
          <div>
            <h2>PHOENIX</h2>
            <span>CLOUD PLATFORM</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          <a href="#overview" className="nav-item active">
            <span>◫</span>
            Overview
          </a>

          <a href="#deployments" className="nav-item">
            <span>▣</span>
            Deployments
          </a>

          <a href="#create" className="nav-item">
            <span>＋</span>
            New deployment
          </a>

          <a href="#logs" className="nav-item">
            <span>▤</span>
            Application logs
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="cluster-card">
            <div className="cluster-dot" />
            <div>
              <strong>Kubernetes</strong>
              <span>Cluster connected</span>
            </div>
          </div>

          <div className="version">PHOENIX v0.6.0</div>
        </div>
      </aside>

      {/* Main content */}
      <main className="main-content">

        {/* Header */}
        <header className="topbar">
          <div>
            <div className="breadcrumb">
              PHOENIX / WORKSPACE
            </div>
            <h1>Cloud Dashboard</h1>
          </div>

          <div className="topbar-right">
            <div className="connection">
              <span className="status-dot" />
              API Connected
            </div>

            <div className="avatar">P</div>
          </div>
        </header>

        <div className="content" id="overview">

          {/* Error message */}
          {error && (
            <div className="alert error-alert">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => setError('')}
                aria-label="Dismiss error"
              >
                ×
              </button>
            </div>
          )}

          {/* Success message */}
          {message && (
            <div className="alert success-alert">
              <span>{message}</span>
              <button
                type="button"
                onClick={() => setMessage('')}
                aria-label="Dismiss message"
              >
                ×
              </button>
            </div>
          )}

          {/* Statistics */}
          <section className="stats-grid">

            <div className="stat-card">
              <span className="stat-label">
                Total Deployments
              </span>
              <strong>{deployments.length}</strong>
              <span className="stat-note">
                Applications in phoenix-apps
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">
                Ready Deployments
              </span>
              <strong>{readyCount}</strong>
              <span className="stat-note">
                Successfully running
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">
                Ready Replicas
              </span>
              <strong>{totalReplicas}</strong>
              <span className="stat-note">
                Available application instances
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">
                Platform Status
              </span>
              <strong className="platform-status">
                Online
              </strong>
              <span className="stat-note">
                Kubernetes API responding
              </span>
            </div>

          </section>

          {/* Create deployment */}
          <section className="panel" id="create">

            <div className="section-heading">
              <div>
                <h2>Create New Deployment</h2>
                <p>
                  Deploy a containerized application to Kubernetes.
                </p>
              </div>

              <span className="panel-tag">
                NEW APP
              </span>
            </div>

            <form onSubmit={createDeployment}>

              <div className="form-grid">

                <label>
                  Application Name

                  <input
                    type="text"
                    name="name"
                    placeholder="my-application"
                    value={form.name}
                    onChange={updateField}
                    minLength={3}
                    maxLength={40}
                    pattern="[a-z]([-a-z0-9]*[a-z0-9])?"
                    title="Use lowercase letters, numbers and hyphens. Start with a letter."
                    required
                  />

                  <small>
                    Lowercase letters, numbers and hyphens.
                  </small>
                </label>

                <label>
                  Docker Image

                  <input
                    type="text"
                    name="image"
                    placeholder="nginx:1.27.5"
                    value={form.image}
                    onChange={updateField}
                    minLength={3}
                    maxLength={200}
                    pattern="[^:]+:.+"
                    title="Provide a Docker image with an explicit version tag."
                    required
                  />

                  <small>
                    Use a Docker Hub image with an explicit version tag.
                  </small>
                </label>

                <label>
                  Replicas

                  <select
                    name="replicas"
                    value={form.replicas}
                    onChange={updateField}
                  >
                    <option value={1}>1 Replica</option>
                    <option value={2}>2 Replicas</option>
                    <option value={3}>3 Replicas</option>
                  </select>

                  <small>
                    Choose between 1 and 3 replicas.
                  </small>
                </label>

                <label>
                  Container Port

                  <input
                    type="number"
                    name="container_port"
                    min="1"
                    max="65535"
                    value={form.container_port}
                    onChange={updateField}
                    required
                  />

                  <small>
                    Port exposed by your application container.
                  </small>
                </label>

              </div>

              <div className="form-footer">
                <span>
                  Deployment namespace: <strong>phoenix-apps</strong>
                </span>

                <button
                  type="submit"
                  className="primary-button"
                  disabled={creating}
                >
                  {creating ? 'Creating...' : '+ Create Deployment'}
                </button>
              </div>

            </form>
          </section>

          {/* Deployment list */}
          <section className="panel" id="deployments">

            <div className="section-heading">
              <div>
                <h2>Your Applications</h2>
                <p>
                  Monitor and manage your Kubernetes deployments.
                </p>
              </div>

              <button
                type="button"
                className="secondary-button"
                onClick={() => loadDeployments()}
              >
                ↻ Refresh
              </button>
            </div>

            {loading ? (
              <div className="empty-state">
                Loading deployments...
              </div>
            ) : deployments.length === 0 ? (
              <div className="empty-state">
                <div className="empty-icon">▣</div>
                <strong>No deployments found</strong>
                Create your first application using the form above.
              </div>
            ) : (

              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>APPLICATION</th>
                      <th>DOCKER IMAGE</th>
                      <th>STATUS</th>
                      <th>REPLICAS</th>
                      <th>ACTIONS</th>
                    </tr>
                  </thead>

                  <tbody>
                    {deployments.map((item) => (
                      <tr key={item.name}>

                        <td>
                          <div className="app-name">
                            <div className="app-symbol">▣</div>
                            <strong>{item.name}</strong>
                          </div>
                        </td>

                        <td className="image-cell">
                          {item.image}
                        </td>

                        <td>
                          <span
                            className={`status-badge ${
                              item.status === 'Ready'
                                ? 'ready'
                                : 'pending'
                            }`}
                          >
                            <span />
                            {item.status}
                          </span>
                        </td>

                        <td>
                          <div className="replica-control">

                            <button
                              type="button"
                              disabled={item.replicas <= 1}
                              onClick={() =>
                                scaleDeployment(
                                  item.name,
                                  item.replicas - 1
                                )
                              }
                              title="Scale down"
                              aria-label={`Scale down ${item.name}`}
                            >
                              −
                            </button>

                            <span>
                              {item.ready_replicas || 0}/{item.replicas}
                            </span>

                            <button
                              type="button"
                              disabled={item.replicas >= 3}
                              onClick={() =>
                                scaleDeployment(
                                  item.name,
                                  item.replicas + 1
                                )
                              }
                              title="Scale up"
                              aria-label={`Scale up ${item.name}`}
                            >
                              +
                            </button>

                          </div>
                        </td>

                        <td>
                          <div className="action-buttons">

                            <button
                              type="button"
                              className="logs-button"
                              onClick={() => showLogs(item.name)}
                            >
                              Logs
                            </button>

                            <button
                              type="button"
                              className="delete-button"
                              onClick={() => deleteDeployment(item.name)}
                            >
                              Delete
                            </button>

                          </div>
                        </td>

                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="table-footer">
              Automatically refreshes every 10 seconds.
            </div>

          </section>

          {/* Application logs */}
          {selectedLogApp && (
            <section className="panel logs-panel" id="logs">

              <div className="section-heading">
                <div>
                  <h2>Application Logs</h2>
                  <p>
                    {selectedLogApp} — Latest 100 log lines
                  </p>
                </div>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => {
                    setSelectedLogApp('')
                    setLogs(null)
                  }}
                >
                  Close Logs
                </button>
              </div>

              {logsLoading ? (
                <div className="empty-state">
                  Loading application logs...
                </div>
              ) : logs ? (

                <div className="log-output">

                  {Array.isArray(logs.logs) && logs.logs.length > 0 ? (

                    logs.logs.map((pod, index) => (
                      <div className="pod-logs" key={pod.pod || index}>

                        <div className="pod-heading">
                          POD: {pod.pod} | STATUS: {pod.status}
                        </div>

                        <pre>
                          {pod.logs || 'No log output available.'}
                        </pre>

                      </div>
                    ))

                  ) : (
                    <div>No application logs available.</div>
                  )}

                </div>

              ) : (
                <div className="empty-state">
                  No logs loaded.
                </div>
              )}

            </section>
          )}

          {/* Footer */}
          <footer className="footer">
            <span>PHOENIX Cloud Platform</span>
            <span>Built with React, FastAPI and Kubernetes</span>
          </footer>

        </div>
      </main>
    </div>
  )
}

export default App
