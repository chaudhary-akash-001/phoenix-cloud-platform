from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from kubernetes.client.rest import ApiException

from kubernetes_client import (
    list_app_deployments,
    create_app_resources,
    delete_app_resources,
    scale_app_deployment,
    get_app_logs,
)

from schemas import DeploymentRequest, ScaleRequest


app = FastAPI(
    title="PHOENIX Cloud Platform",
    description="Your own cloud deployment platform",
    version="0.5.0",
)


@app.get("/")
def home():
    return {
        "project": "PHOENIX",
        "message": "Welcome to your own cloud platform!",
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "phoenix-core-api",
    }


@app.get("/api/v1/deployments")
def get_deployments():
    try:
        deployments = list_app_deployments()
        return {
            "namespace": "phoenix-apps",
            "count": len(deployments),
            "deployments": deployments,
        }
    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to communicate with Kubernetes.",
        )


@app.post("/api/v1/deployments", status_code=201)
def create_deployment(request: DeploymentRequest):
    try:
        return create_app_resources(request)
    except ApiException as error:
        if error.status == 409:
            raise HTTPException(
                status_code=409,
                detail="An application with this name already exists.",
            )
        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not create the application.",
        )


@app.delete("/api/v1/deployments/{name}")
def delete_deployment(name: str):
    try:
        return delete_app_resources(name)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ApiException as error:
        if error.status == 404:
            raise HTTPException(status_code=404, detail="Application not found.")
        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not delete the application.",
        )


@app.patch("/api/v1/deployments/{name}/scale")
def scale_deployment(name: str, request: ScaleRequest):
    try:
        return scale_app_deployment(name, request.replicas)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ApiException as error:
        if error.status == 404:
            raise HTTPException(status_code=404, detail="Application not found.")
        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not scale the application.",
        )


@app.get("/api/v1/deployments/{name}/logs")
def get_deployment_logs(name: str, tail_lines: int = 100):
    if tail_lines < 1 or tail_lines > 500:
        raise HTTPException(
            status_code=422,
            detail="tail_lines must be between 1 and 500.",
        )

    try:
        return get_app_logs(name, tail_lines)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ApiException as error:
        if error.status == 404:
            raise HTTPException(status_code=404, detail="Application not found.")
        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not retrieve application logs.",
        )
