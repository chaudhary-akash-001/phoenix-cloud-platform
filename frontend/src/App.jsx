
import { useCallback, useEffect, useState } from 'react'
import './App.css'

const API = ''
const BUILD_NAME = 'phoenix-core-github-build'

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

  // GitHub repository state.
  const [githubUrl, setGithubUrl] = useState('')
  const [githubRepository, setGithubRepository] = useState(null)
  const [githubLoading, setGithubLoading] = useState(false)
  const [githubError, setGithubError] = useState('')

  // Build management state.
  const [builds, setBuilds] = useState([])
  const [buildLoading, setBuildLoading] = useState(false)
  const [buildCreating, setBuildCreating] = useState(false)
  const [buildError, setBuildError] = useState('')
  const [buildMessage, setBuildMessage] = useState('')
  const [buildLogs, setBuildLogs] = useState(null)
  const [buildLogsLoading, setBuildLogsLoading] = useState(false)

  const [form, setForm] = useState({
    name: '',
    image: '',
    replicas: 1,
    container_port: 8000,
  })

  // Load deployments.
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

  // Load build status.
  const loadBuilds = useCallback(async () => {
    setBuildLoading(true)

    try {
      const data = await apiRequest('/api/v1/builds')
      setBuilds(data.builds || [])
      setBuildError('')
    } catch (err) {
      setBuildError(err.message)
    } finally {
      setBuildLoading(false)
    }
  }, [])

  // Initial loading and automatic refresh.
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
        if (active) setError(err.message)
      } finally {
        if (active) setLoading(false)
      }
    }

    initialLoad()

    const deploymentInterval = setInterval(() => {
      if (active) loadDeployments()
    }, 10000)

    return () => {
      active = false
      clearInterval(deploymentInterval)
    }
  }, [loadDeployments])

  // Refresh builds independently.
  useEffect(() => {
    let active = true

    const initialLoad = async () => {
      try {
        const data = await apiRequest('/api/v1/builds')

        if (active) {
          setBuilds(data.builds || [])
          setBuildError('')
        }
      } catch (err) {
        if (active) setBuildError(err.message)
      }
    }

    initialLoad()

    const buildInterval = setInterval(() => {
      if (active) loadBuilds()
    }, 10000)

    return () => {
      active = false
      clearInterval(buildInterval)
    }
  }, [loadBuilds])

  // Update deployment form.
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

  // Validate GitHub repository.
  const validateGithubRepository = async (event) => {
    event.preventDefault()

    setGithubLoading(true)
    setGithubError('')
    setGithubRepository(null)

    try {
      const result = await apiRequest(
        '/api/v1/github/repositories/validate',
        {
          method: 'POST',
          body: JSON.stringify({
            repository_url: githubUrl.trim(),
          }),
        }
      )

      setGithubRepository(result.repository)
    } catch (err) {
      setGithubError(err.message)
    } finally {
      setGithubLoading(false)
    }
  }

  // Create Kubernetes deployment.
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

  // Scale deployment.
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

  // Delete deployment.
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

  // Start the approved PHOENIX build.
  const startBuild = async () => {
    const confirmed = window.confirm(
      'Start the PHOENIX GitHub build?'
    )

    if (!confirmed) return

    setBuildCreating(true)
    setBuildError('')
    setBuildMessage('')
    setBuildLogs(null)

    try {
      const result = await apiRequest('/api/v1/builds', {
        method: 'POST',
      })

      setBuildMessage(
        result.message || 'Build submitted successfully.'
      )

      await loadBuilds()
    } catch (err) {
      setBuildError(err.message)
    } finally {
      setBuildCreating(false)
    }
  }

  // Load logs for a build.
  const showBuildLogs = async (buildName) => {
    setBuildLogs(null)
    setBuildLogsLoading(true)
    setBuildError('')

    try {
      const data = await apiRequest(
        `/api/v1/builds/${buildName}/logs?tail_lines=200`
      )

      setBuildLogs(data)
    } catch (err) {
      setBuildError(err.message)
    } finally {
      setBuildLogsLoading(false)
    }
  }

  // Remove a build Job.
  const removeBuild = async (buildName) => {
    const confirmed = window.confirm(
      'Delete the PHOENIX build Job? This removes its Job and associated Pod; it does not preserve its logs.'
    )

    if (!confirmed) return

    setBuildError('')
    setBuildMessage('')
    setBuildLogs(null)

    try {
      const result = await apiRequest(
        `/api/v1/builds/${buildName}`,
        { method: 'DELETE' }
      )

      setBuildMessage(
        result.message || 'Build Job deletion requested.'
      )

      await loadBuilds()
    } catch (err) {
      setBuildError(err.message)
    }
  }

  const readyCount = deployments.filter(
    (item) => item.status === 'Ready'
  ).length

  const totalReplicas = deployments.reduce(
    (total, item) => total + (item.ready_replicas || 0),
    0
  )

  const currentBuild = builds.find(
    (item) => item.id === BUILD_NAME
  )

  const buildStatusClass = (status) => {
    if (status === 'Succeeded') return 'ready'
    if (status === 'Failed') return 'pending'
    return 'pending'
  }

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

          <a href="#github" className="nav-item">
            <span>⌘</span>
            GitHub Repositories
          </a>

          <a href="#builds" className="nav-item">
            <span>⚙</span>
            Build Management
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

          <div className="version">PHOENIX v0.7.0</div>
        </div>
      </aside>

      {/* Main content */}
      <main className="main-content">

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

          {/* General errors */}
          {error && (
            <div className="alert error-alert" role="alert">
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

          {message && (
            <div className="alert success-alert" role="status">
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

          {/* Dashboard statistics */}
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

          {/* GitHub integration */}
          <section className="panel" id="github">

            <div className="section-heading">
              <div>
                <h2>Connect GitHub Repository</h2>

                <p>
                  Connect a public GitHub repository to PHOENIX.
                </p>
              </div>

              <span className="panel-tag">GITHUB</span>
            </div>

            <form
              className="github-form"
              onSubmit={validateGithubRepository}
            >
              <label>
                Public GitHub Repository URL

                <input
                  type="url"
                  placeholder="https://github.com/owner/repository"
                  value={githubUrl}
                  onChange={(event) => {
                    setGithubUrl(event.target.value)
                    setGithubRepository(null)
                    setGithubError('')
                  }}
                  required
                />

                <small>
                  Enter an HTTPS URL for a public GitHub repository.
                </small>
              </label>

              <button
                type="submit"
                className="primary-button"
                disabled={githubLoading || !githubUrl.trim()}
              >
                {githubLoading
                  ? 'Validating...'
                  : 'Validate Repository'}
              </button>
            </form>

            {githubError && (
              <div className="alert error-alert" role="alert">
                {githubError}
              </div>
            )}

            {githubRepository && (
              <div className="github-repository-card">

                <div className="github-repository-header">
                  <strong>
                    {githubRepository.full_name}
                  </strong>

                  <span className="github-visibility">
                    PUBLIC
                  </span>
                </div>

                <p>
                  {githubRepository.description ||
                    'No repository description available.'}
                </p>

                <div className="github-repository-details">
                  <span>
                    <strong>Language:</strong>{' '}
                    {githubRepository.language || 'Not specified'}
                  </span>

                  <span>
                    <strong>Default branch:</strong>{' '}
                    {githubRepository.default_branch || 'Not specified'}
                  </span>
                </div>

                <a
                  href={githubRepository.html_url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Open repository on GitHub ↗
                </a>

              </div>
            )}

          </section>

          {/* Build Management */}
          <section className="panel" id="builds">

            <div className="section-heading">
              <div>
                <h2>Build Management</h2>

                <p>
                  Start and monitor the approved PHOENIX GitHub build.
                </p>
              </div>

              <span className="panel-tag">BUILDKIT</span>
            </div>

            <div className="github-repository-card">
              <strong>PHOENIX Core Build</strong>

              <p>
                Builds the PHOENIX backend from its configured public
                GitHub repository.
              </p>

              <div className="github-repository-details">
                <span>
                  <strong>Namespace:</strong> phoenix-builds
                </span>

                <span>
                  <strong>Source:</strong> main
                </span>
              </div>

              <a
                href="https://github.com/chaudhary-akash-001/phoenix-cloud-platform"
                target="_blank"
                rel="noopener noreferrer"
              >
                View source repository ↗
              </a>
            </div>

            {buildError && (
              <div className="alert error-alert" role="alert">
                <span>{buildError}</span>

                <button
                  type="button"
                  onClick={() => setBuildError('')}
                  aria-label="Dismiss build error"
                >
                  ×
                </button>
              </div>
            )}

            {buildMessage && (
              <div className="alert success-alert" role="status">
                <span>{buildMessage}</span>

                <button
                  type="button"
                  onClick={() => setBuildMessage('')}
                  aria-label="Dismiss build message"
                >
                  ×
                </button>
              </div>
            )}

            <div className="form-footer">
              <span>
                {currentBuild
                  ? `Current build: ${currentBuild.status}`
                  : 'No active or retained build Job found.'}
              </span>

              <div className="action-buttons">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={loadBuilds}
                  disabled={buildLoading}
                >
                  {buildLoading ? 'Refreshing...' : '↻ Refresh'}
                </button>

                <button
                  type="button"
                  className="primary-button"
                  onClick={startBuild}
                  disabled={
                    buildCreating ||
                    buildLoading ||
                    Boolean(currentBuild)
                  }
                >
                  {buildCreating ? 'Starting...' : '+ Start Build'}
                </button>
              </div>
            </div>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>BUILD</th>
                    <th>STATUS</th>
                    <th>SOURCE</th>
                    <th>RESULT</th>
                    <th>ACTIONS</th>
                  </tr>
                </thead>

                <tbody>
                  {builds.map((build) => (
                    <tr key={build.id}>
                      <td>
                        <strong>{build.id}</strong>
                      </td>

                      <td>
                        <span
                          className={`status-badge ${
                            buildStatusClass(build.status)
                          }`}
                        >
                          <span />
                          {build.status}
                        </span>
                      </td>

                      <td>{build.source_ref || 'Unknown'}</td>

                      <td>
                        {build.succeeded
                          ? 'Completed'
                          : build.failed
                            ? 'Failed'
                            : build.active
                              ? 'In progress'
                              : 'Waiting'}
                      </td>

                      <td>
                        <div className="action-buttons">
                          <button
                            type="button"
                            className="logs-button"
                            onClick={() => showBuildLogs(build.id)}
                          >
                            Logs
                          </button>

                          <button
                            type="button"
                            className="delete-button"
                            onClick={() => removeBuild(build.id)}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}

                  {!buildLoading && builds.length === 0 && (
                    <tr>
                      <td colSpan="5">
                        No build Jobs found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="table-footer">
              Build status refreshes every 10 seconds.
              Only one PHOENIX build Job is supported at a time.
            </div>

            {/* Build logs */}
            {buildLogsLoading && (
              <div className="empty-state">
                Loading build logs...
              </div>
            )}

            {buildLogs && (
              <div className="log-output">

                <div className="section-heading">
                  <div>
                    <h3>Build Output</h3>

                    <p>
                      Build: {buildLogs.build} |
                      Status: {buildLogs.status}
                    </p>
                  </div>

                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => setBuildLogs(null)}
                  >
                    Close
                  </button>
                </div>

                <div className="pod-logs">
                  <div className="pod-heading">
                    CHECKOUT SOURCE
                  </div>

                  <pre>
                    {buildLogs.checkout_source ||
                      'Checkout logs are not available yet.'}
                  </pre>
                </div>

                <div className="pod-logs">
                  <div className="pod-heading">
                    BUILDKIT
                  </div>

                  <pre>
                    {buildLogs.buildkit ||
                      'BuildKit logs are not available yet.'}
                  </pre>
                </div>

              </div>
            )}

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

              <span className="panel-tag">NEW APP</span>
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
                    pattern="[a-z][a-z0-9-]*[a-z0-9]"
                    title="Use lowercase letters, numbers and hyphens."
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
                  Deployment namespace:{' '}
                  <strong>phoenix-apps</strong>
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
                onClick={loadDeployments}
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
                      <div
                        className="pod-logs"
                        key={pod.pod || index}
                      >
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
