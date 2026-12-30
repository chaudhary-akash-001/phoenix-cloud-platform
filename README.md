# PHOENIX — Build Your Own Cloud Platform

**A self-service cloud deployment platform built with Python, FastAPI, Docker, and Kubernetes.**

PHOENIX is a cloud platform engineering project designed to simplify application deployment and management through a REST API. It provides an API-driven interface for creating, listing, scaling, retrieving logs for, and deleting containerized applications running on Kubernetes.

The project demonstrates practical cloud engineering concepts, including containerization, Kubernetes orchestration, API development, application logging, resource management, and container security.

## Architecture

```text
                 Developer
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

## Technology Stack

| Component | Technology |
|---|---|
| Operating System | Ubuntu Linux |
| Backend | Python, FastAPI |
| API Server | Uvicorn |
| Containerization | Docker |
| Orchestration | Kubernetes (K3s) |
| Kubernetes SDK | Python Kubernetes Client |
| Validation | Pydantic |
| Version Control | Git and GitHub |

## Implemented Features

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

## API Endpoints

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Platform information |
| GET | `/health` | API health check |
| GET | `/api/v1/deployments` | List applications |
| POST | `/api/v1/deployments` | Create an application |
| PATCH | `/api/v1/deployments/{name}/scale` | Scale an application |
| GET | `/api/v1/deployments/{name}/logs` | Retrieve application logs |
| DELETE | `/api/v1/deployments/{name}` | Delete an application |

Interactive API documentation is available at `/docs` when the API is running.

## Example API Requests

### Create an application

```bash
curl -X POST http://localhost:8000/api/v1/deployments \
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
curl http://localhost:8000/api/v1/deployments
```

### Scale an application

```bash
curl -X PATCH \
  http://localhost:8000/api/v1/deployments/my-nginx/scale \
  -H "Content-Type: application/json" \
  -d '{"replicas": 2}'
```

### Retrieve application logs

```bash
curl "http://localhost:8000/api/v1/deployments/my-nginx/logs?tail_lines=100"
```

### Delete an application

```bash
curl -X DELETE \
  http://localhost:8000/api/v1/deployments/my-nginx
```

## Local Development

### Requirements

- Ubuntu or another supported Linux distribution
- Python 3.10+
- Docker Engine
- K3s or another compatible Kubernetes cluster
- Git

### Clone the repository

```bash
git clone https://github.com/chaudhary-akash-001/phoenix-cloud-platform.git
cd phoenix-cloud-platform
```

### Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the API

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

The backend requires access to a configured Kubernetes cluster and the appropriate Kubernetes permissions.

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

**Version:** 0.5.0

Currently implemented and tested:

- FastAPI backend.
- Kubernetes deployment and service management.
- Application listing and replica scaling.
- Application log retrieval.
- Docker-based demo application.
- Local K3s deployment.

## Current Limitations

- Designed and tested on a single-node local K3s cluster.
- Container images are currently restricted to Docker Hub.
- Replica count is limited to 1–3 through API validation.
- No GitHub repository integration yet.
- No React dashboard yet.
- No production AWS deployment yet.
- Automated autoscaling and monitoring are planned, not implemented.

## Roadmap

- [x] FastAPI backend foundation
- [x] Docker containerization
- [x] Kubernetes integration
- [x] Application deployment management
- [x] Replica scaling API
- [x] Application logging API
- [ ] React-based cloud dashboard
- [ ] GitHub repository integration
- [ ] Automated Docker image builds
- [ ] Application routing and custom URLs
- [ ] Prometheus and Grafana monitoring
- [ ] Automated autoscaling
- [ ] Deployment rollback
- [ ] AWS infrastructure using Terraform
- [ ] CI/CD pipeline

## Project Goal

The long-term goal of PHOENIX is to evolve into a self-service cloud application platform where developers can deploy, manage, monitor, and scale applications through a simple interface.

**Built as a hands-on Cloud Engineering portfolio project.**
