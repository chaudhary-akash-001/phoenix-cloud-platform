from fastapi import FastAPI
from datetime import datetime, timezone

app = FastAPI(
    title="PHOENIX Cloud Platform",
    description="Your own cloud deployment platform",
    version="0.1.0"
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
