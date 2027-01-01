
import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from kubernetes.client.rest import ApiException

from kubernetes_client import (
    list_app_deployments,
    create_app_resources,
    delete_app_resources,
    scale_app_deployment,
    get_app_logs,
)

from schemas import (
    DeploymentRequest,
    ScaleRequest,
    GitHubRepositoryRequest,
)

from github_service import (
    GitHubRepositoryError,
    get_public_github_repository,
)

from auth_service import (
    initialize_database,
    authenticate_user,
    create_session,
    get_session_user,
    revoke_session,
)

from build_service import (
    BuildAlreadyExistsError,
    BuildNotFoundError,
    create_build,
    list_builds,
    get_build,
    get_build_logs,
    delete_build,
)


app = FastAPI(
    title="PHOENIX Cloud Platform",
    description="Your own cloud deployment platform",
    version="0.8.0",
)


# --------------------------------------------------
# Platform endpoints
# --------------------------------------------------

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


# --------------------------------------------------
# GitHub repository endpoints
# --------------------------------------------------

@app.post("/api/v1/github/repositories/validate")
def validate_github_repository(
    request: GitHubRepositoryRequest,
):
    try:
        repository = get_public_github_repository(
            request.repository_url
        )

        return {
            "valid": True,
            "repository": repository,
        }

    except GitHubRepositoryError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=error.message,
        )


# --------------------------------------------------
# Build management endpoints
# --------------------------------------------------

@app.post("/api/v1/builds", status_code=202)
def start_build():
    """
    Start the fixed, approved PHOENIX backend build.

    The build template controls the repository, source
    revision, containers, volumes and security settings.
    """

    try:
        return create_build()

    except BuildAlreadyExistsError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )

    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to create the PHOENIX build Job.",
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.get("/api/v1/builds")
def get_builds():
    try:
        return list_builds()

    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to list PHOENIX builds.",
        )


@app.get("/api/v1/builds/{build_name}")
def get_build_details(build_name: str):
    try:
        return get_build(build_name)

    except BuildNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve build status.",
        )


@app.get("/api/v1/builds/{build_name}/logs")
def get_build_output(
    build_name: str,
    tail_lines: int = 200,
):
    if tail_lines < 1 or tail_lines > 500:
        raise HTTPException(
            status_code=422,
            detail="tail_lines must be between 1 and 500.",
        )

    try:
        return get_build_logs(
            build_name,
            tail_lines,
        )

    except BuildNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve build logs.",
        )


@app.delete("/api/v1/builds/{build_name}")
def cancel_build(build_name: str):
    try:
        return delete_build(build_name)

    except BuildNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except ApiException:
        raise HTTPException(
            status_code=503,
            detail="Unable to delete the PHOENIX build Job.",
        )


# --------------------------------------------------
# Kubernetes deployment endpoints
# --------------------------------------------------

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
        raise HTTPException(
            status_code=403,
            detail=str(error),
        )

    except ApiException as error:
        if error.status == 404:
            raise HTTPException(
                status_code=404,
                detail="Application not found.",
            )

        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not delete the application.",
        )


@app.patch("/api/v1/deployments/{name}/scale")
def scale_deployment(
    name: str,
    request: ScaleRequest,
):
    try:
        return scale_app_deployment(
            name,
            request.replicas,
        )

    except PermissionError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        )

    except ApiException as error:
        if error.status == 404:
            raise HTTPException(
                status_code=404,
                detail="Application not found.",
            )

        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not scale the application.",
        )


@app.get("/api/v1/deployments/{name}/logs")
def get_deployment_logs(
    name: str,
    tail_lines: int = 100,
):
    if tail_lines < 1 or tail_lines > 500:
        raise HTTPException(
            status_code=422,
            detail="tail_lines must be between 1 and 500.",
        )

    try:
        return get_app_logs(name, tail_lines)

    except PermissionError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        )

    except ApiException as error:
        if error.status == 404:
            raise HTTPException(
                status_code=404,
                detail="Application not found.",
            )

        raise HTTPException(
            status_code=503,
            detail="Kubernetes could not retrieve application logs.",
        )


# --------------------------------------------------
# Authentication
# --------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


# Initialize the SQLite authentication database.
initialize_database()


def allowed_origins():
    configured = os.getenv(
        "PHOENIX_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    return {
        origin.strip().rstrip("/")
        for origin in configured.split(",")
        if origin.strip()
    }


@app.middleware("http")
async def authentication_middleware(request: Request, call_next):
    path = request.url.path

    # Kubernetes health probes and the public home page.
    if path in ("/health", "/"):
        return await call_next(request)

    if path.startswith("/api/v1/"):
        # Protect cookie-authenticated requests against cross-site writes.
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin", "").rstrip("/")
            if not origin or origin not in allowed_origins():
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Request origin is not allowed."},
                )

        # Login is the only unauthenticated API operation.
        if path == "/api/v1/auth/login":
            return await call_next(request)

        token = request.cookies.get("phoenix_session")
        user = get_session_user(token)

        if user is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "Authentication required."},
            )

        request.state.user = user

    return await call_next(request)


@app.post("/api/v1/auth/login")
def login(credentials: LoginRequest, response: Response):

    user = authenticate_user(
        credentials.username,
        credentials.password,
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
        )

    token = create_session(user["id"])

    secure_cookie = os.getenv(
        "PHOENIX_COOKIE_SECURE", "false"
    ).lower() in ("1", "true", "yes")

    response.set_cookie(
        key="phoenix_session",
        value=token,
        max_age=60 * 60 * 8,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        path="/",
    )

    return {"authenticated": True, "user": user}


@app.get("/api/v1/auth/me")
def current_user(request: Request):
    return {
        "authenticated": True,
        "user": request.state.user,
    }


@app.post("/api/v1/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("phoenix_session")
    revoke_session(token)

    response.delete_cookie(
        key="phoenix_session",
        path="/",
        httponly=True,
        secure=os.getenv(
            "PHOENIX_COOKIE_SECURE", "false"
        ).lower() in ("1", "true", "yes"),
        samesite="lax",
    )

    return {"authenticated": False, "message": "Logged out."}
