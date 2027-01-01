# PHOENIX — Build Your Own Cloud Platform

**A self-service cloud deployment platform built with React, Python, FastAPI, Docker, and Kubernetes.**

PHOENIX is a cloud platform engineering project designed to simplify application deployment and management through a REST API and web dashboard.

It provides authenticated application management, Kubernetes deployment operations, GitHub repository validation, and a controlled Kubernetes-based container build workflow.

The project demonstrates practical cloud engineering concepts, including containerization, Kubernetes orchestration, API development, frontend development, application logging, resource management, and container security.

## Architecture

```text
                 Developer
                     |
                     v
             React Dashboard
                     |
                     v
              FastAPI REST API
                     |
                     v
             Kubernetes Client
                     |
                     v
               K3s Cluster
                     |
                phoenix-apps
                     |
              +------+------+
              |             |
         Deployment      Service
              |
         Application Pod
              |
         Container Logs
```

## Application Screenshots

### Login
![PHOENIX Login](docs/screenshots/login.png)

### Cloud Dashboard
![PHOENIX Dashboard](docs/screenshots/dashboard.png)

### Build Management
![PHOENIX Build Management](docs/screenshots/build-management.png)

### Deployment Management
![PHOENIX Deployments](docs/screenshots/deployments.png)

---

## Technology Stack

| Component | Technology |
|---|---|
| Operating System | Ubuntu Linux |
| Frontend | React |
| Frontend Build Tool | Vite |
| Frontend Styling | CSS |
| Backend | Python, FastAPI |
| API Server | Uvicorn |
| Containerization | Docker |
| Orchestration | Kubernetes (K3s) |
| Kubernetes SDK | Python Kubernetes Client |
| Validation | Pydantic |
| Authentication | Argon2, SQLite, HTTP-only session cookies |
| Build workflow | GitHub, Kubernetes Jobs, BuildKit |
| Version Control | Git and GitHub |

## Implemented Features

### Backend

- Session-based authentication with Argon2 password hashing.
- HTTP-only authentication cookies and session revocation.
- Persistent SQLite authentication storage using a Kubernetes PVC.
- Protected API endpoints and allowed-origin checks.
- Public GitHub repository validation.
- Controlled Kubernetes Job-based GitHub build workflow using BuildKit.
- Build status, logs, listing, and deletion endpoints.
- REST API for application management.
- Create Kubernetes deployments and services.
- List PHOENIX-managed applications.
- Scale application replicas through an API.
- Delete application resources safely.
- Retrieve application logs with timestamps.
- Validate deployment requests and container image names.
- Enforce replica and log retrieval limits.
- Run application containers with restricted security settings.
- Kubernetes health checks and deployment rollout verification.

### Frontend Dashboard

- Authentication screen and session persistence.
- Signed-in user display and logout.
- React-based self-service dashboard.
- Deployment statistics and application status.
- Application deployment creation form.
- Docker image and container port configuration.
- Replica scaling controls.
- Application logs viewer.
- Deployment deletion with confirmation.
- Automatic deployment list refresh every 10 seconds.
- Responsive dashboard layout.
- FastAPI integration through the Vite development proxy.

## API Endpoints

Backend API base URL: `http://localhost:8090` when using the current local Kubernetes port-forward configuration.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Platform information |
| GET | `/health` | API health check |
| POST | `/api/v1/auth/login` | Authenticate a user |
| GET | `/api/v1/auth/me` | Check the current session |
| POST | `/api/v1/auth/logout` | End the current session |
| POST | `/api/v1/github/repositories/validate` | Validate a public GitHub repository |
| POST | `/api/v1/builds` | Start the approved build Job |
| GET | `/api/v1/builds` | List builds |
| GET | `/api/v1/builds/{build_name}` | Get build status |
| GET | `/api/v1/builds/{build_name}/logs` | Retrieve build logs |
| DELETE | `/api/v1/builds/{build_name}` | Delete a build Job |
| GET | `/api/v1/deployments` | List applications |
| POST | `/api/v1/deployments` | Create an application |
| PATCH | `/api/v1/deployments/{name}/scale` | Scale an application |
| GET | `/api/v1/deployments/{name}/logs` | Retrieve application logs |
| DELETE | `/api/v1/deployments/{name}` | Delete an application |

Interactive API documentation is available at `/docs` when the API is running.

## Local Development

### Requirements

- Ubuntu or another supported Linux distribution
- Python 3.10+
- Node.js and npm
- Docker Engine
- K3s or another compatible Kubernetes cluster
- Git

### Clone the repository

```bash
git clone https://github.com/chaudhary-akash-001/phoenix-cloud-platform.git
cd phoenix-cloud-platform
```

### Backend Setup

Create a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend API:

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

The backend requires access to a configured Kubernetes cluster and appropriate Kubernetes permissions.

### Kubernetes API Port Forward

In another terminal, run:

```bash
sudo kubectl port-forward \
  -n phoenix \
  service/phoenix-core 8090:8000
```

Keep this terminal open while using the local frontend.

Verify the API:

```bash
curl http://localhost:8090/health
```

### Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
```

Start the React development server:

```bash
npm run dev
```

Open the dashboard:

```text
http://localhost:5173/
```

The Vite development server proxies `/api` and `/health` requests to the Kubernetes API at `http://127.0.0.1:8090`.

The Kubernetes port-forward must remain active for dashboard API requests to work.

### Frontend Quality Checks

Run ESLint:

```bash
cd frontend
npm run lint
```

Create a production build:

```bash
npm run build
```

The generated production files are placed in `frontend/dist/`.

## End-to-End Verification

PHOENIX dashboard operations were tested against the local single-node K3s cluster.

Verified scenarios:

- Created the `phoenix-ui-test` application through the React dashboard.
- Verified its Kubernetes Deployment, Pod, and Service.
- Confirmed the application Pod reached Ready status.
- Verified the Service received a Pod endpoint.
- Scaled the test application from 1 to 2 replicas and back to 1 through the dashboard.
- Deleted the test application through the dashboard.
- Confirmed its Deployment, Pod, and Service were removed.
- Confirmed the original `phoenix-demo` application remained available.
- Verified invalid application names and `latest` image tags were rejected with HTTP 422.
- Verified duplicate application creation was rejected with HTTP 409.
- Verified the API health endpoint returned HTTP 200.
- Confirmed `npm run lint` and `npm run build` completed successfully.

These tests demonstrate the core application management workflow in the local development environment. They do not represent production-scale testing.

## Example API Requests

### Create an application

```bash
curl -X POST http://localhost:8090/api/v1/deployments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-nginx",
    "image": "nginx:1.27.5",
    "replicas": 1,
    "container_port": 80
  }'
```

### List applications

```bash
curl http://localhost:8090/api/v1/deployments
```

### Scale an application

```bash
curl -X PATCH \
  http://localhost:8090/api/v1/deployments/my-nginx/scale \
  -H "Content-Type: application/json" \
  -d '{"replicas": 2}'
```

### Retrieve application logs

```bash
curl "http://localhost:8090/api/v1/deployments/my-nginx/logs?tail_lines=100"
```

### Delete an application

```bash
curl -X DELETE \
  http://localhost:8090/api/v1/deployments/my-nginx
```

**Warning:** Create, scale, and delete API requests modify actual Kubernetes resources.

## Authentication and Build Workflow

PHOENIX includes a local user authentication system with Argon2 password hashing, SQLite-backed user and session records, HTTP-only session cookies, and session expiration.

The authentication database is stored on a persistent Kubernetes volume. The initial administrator account is created using the backend's `create_admin.py` utility. Passwords should never be committed to Git or included in project documentation.

The GitHub integration validates public repository URLs and provides a controlled build Job using a fixed Kubernetes manifest and BuildKit. The current workflow exports an OCI image archive; automatic image publishing and application deployment are not implemented.

The build workflow is implemented in the source code, but a complete fresh GitHub-to-build end-to-end run remains to be verified.

## Security Practices

PHOENIX incorporates several Kubernetes security controls:

- Non-root application containers.
- Disabled privilege escalation.
- Dropped Linux capabilities.
- RuntimeDefault seccomp profile.
- Resource requests and limits.
- Disabled automatic service-account token mounting for managed application pods.
- Application ownership checks before resource deletion or scaling.
- Input validation for deployment names and container images.

## Current Project Status

**Development version:** 0.8.0 (authentication and build workflow; published GitHub tag: v0.8.0)

Implemented and verified:

- FastAPI backend and REST API.
- Docker-based application deployment.
- Kubernetes deployment and service management.
- Application listing, scaling, deletion, and log retrieval.
- Deployment request and Docker image validation.
- Kubernetes application security controls.
- React self-service cloud dashboard.
- Dashboard integration with the FastAPI backend.
- Dashboard Create, Scale, and Delete operations.
- User authentication and session management.
- Persistent authentication database storage.
- GitHub repository validation and controlled build Job implementation.
- Application status and deployment statistics.
- Frontend ESLint and production build checks.
- End-to-end testing on a local K3s cluster.

## Current Limitations

- Designed and tested on a single-node local K3s cluster.
- Container images are currently restricted to Docker Hub.
- Replica count is limited to 1–3 through API validation.
- GitHub builds currently export an OCI archive and do not automatically publish or deploy images.
- Full end-to-end verification of the new GitHub build workflow remains outstanding.
- Production AWS deployment is not implemented.
- Automated autoscaling and monitoring are planned, not implemented.
- End-to-end verification has been performed locally; production-scale testing remains outstanding.

## Roadmap

- [x] FastAPI backend foundation
- [x] Docker containerization
- [x] Kubernetes integration
- [x] Application deployment management
- [x] Replica scaling API
- [x] Application logging API
- [x] React-based cloud dashboard
- [x] Frontend-to-backend API integration
- [x] End-to-end testing of dashboard deployment controls
- [x] GitHub repository validation
- [x] Controlled Kubernetes build Job implementation
- [ ] Automated image publishing and deployment
- [ ] Application routing and custom URLs
- [ ] Prometheus and Grafana monitoring
- [ ] Automated autoscaling
- [ ] Deployment rollback
- [ ] AWS infrastructure using Terraform
- [ ] CI/CD pipeline

## Project Goal

The long-term goal of PHOENIX is to evolve into a self-service cloud application platform where developers can deploy, manage, monitor, and scale applications through a simple interface.

**Built as a hands-on Cloud Engineering portfolio project.**
