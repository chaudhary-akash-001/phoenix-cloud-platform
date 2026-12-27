
from fastapi import FastAPI, HTTPException
from datetime import datetime, timezone

from kubernetes_client import list_app_deployments

app = FastAPI(
    title="PHOENIX Cloud Platform",
    description="Your own cloud deployment platform",
    version="0.2.0"
)


@app.get("/")
def home():
    return {
        "project": "PHOENIX",
        "message": "Welcome to your own cloud platform!",
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "phoenix-core-api"
    }


@app.get("/api/v1/deployments")
def get_deployments():
    try:
        deployments = list_app_deployments()

        return {
            "namespace": "phoenix-apps",
            "count": len(deployments),
            "deployments": deployments
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Kubernetes API communication failed: {str(error)}"
        )
