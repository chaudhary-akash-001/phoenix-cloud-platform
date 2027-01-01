
import re

from pydantic import BaseModel, Field, field_validator


class DeploymentRequest(BaseModel):
    name: str = Field(
        min_length=3,
        max_length=40,
        description="Application name"
    )

    image: str = Field(
        min_length=3,
        max_length=200,
        description="Container image with an explicit version tag"
    )

    replicas: int = Field(
        default=1,
        ge=1,
        le=3
    )

    container_port: int = Field(
        default=8000,
        ge=1,
        le=65535
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not re.fullmatch(r"[a-z][a-z0-9-]*[a-z0-9]", value):
            raise ValueError(
                "Name must be lowercase, start with a letter, "
                "end with a letter or digit, and contain only "
                "letters, digits and hyphens."
            )
        return value

    @field_validator("image")
    @classmethod
    def validate_image(cls, value):
        if any(char.isspace() for char in value):
            raise ValueError("Image cannot contain whitespace.")

        if ":" not in value:
            raise ValueError("Image must include an explicit version tag.")

        repository, tag = value.rsplit(":", 1)

        parts = repository.split("/")
        first_part = parts[0].lower()

        if "." in first_part or ":" in first_part:
            if first_part not in {"docker.io", "index.docker.io"}:
                raise ValueError("Only Docker Hub images are currently allowed.")

        for part in parts:
            if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", part):
                raise ValueError("Invalid container image repository.")

        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", tag):
            raise ValueError("Invalid image tag.")

        if tag.lower() == "latest":
            raise ValueError("Use a specific image version, not latest.")

        return value


class ScaleRequest(BaseModel):
    replicas: int = Field(
        ge=1,
        le=3,
        description="Desired number of application replicas (1–3)"
    )
class GitHubRepositoryRequest(BaseModel):
    repository_url: str = Field(
        min_length=1,
        max_length=300,
        description="HTTPS URL of a public GitHub repository"
    )
