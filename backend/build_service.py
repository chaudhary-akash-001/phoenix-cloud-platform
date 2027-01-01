
from pathlib import Path

import yaml
from kubernetes import client
from kubernetes.client.rest import ApiException

from kubernetes_client import get_kubernetes_clients


BUILD_NAMESPACE = "phoenix-builds"
BUILD_JOB_NAME = "phoenix-core-github-build"

BUILD_LABEL_SELECTOR = (
    "app.kubernetes.io/managed-by=phoenix,"
    "app.kubernetes.io/name=phoenix-core-github-build"
)

BUILD_TEMPLATE_PATH = (
    Path(__file__).resolve().parent
    / "build_templates"
    / "phoenix-core-github-build-job.yaml"
)


class BuildAlreadyExistsError(Exception):
    """Raised when the controlled PHOENIX build already exists."""


class BuildNotFoundError(Exception):
    """Raised when a requested PHOENIX build does not exist."""


def get_build_kubernetes_clients():
    """Load Kubernetes configuration and initialize build clients."""

    # Reuse the existing in-cluster configuration.
    get_kubernetes_clients()

    batch_api = client.BatchV1Api()
    core_api = client.CoreV1Api()

    return batch_api, core_api


def load_build_template():
    """
    Load the fixed, application-packaged build Job template.

    Dashboard users cannot provide Kubernetes YAML or override
    the repository, commit, containers, or security configuration.
    """

    if not BUILD_TEMPLATE_PATH.is_file():
        raise RuntimeError(
            "PHOENIX build Job template was not found."
        )

    try:
        with BUILD_TEMPLATE_PATH.open(
            "r",
            encoding="utf-8",
        ) as file:
            manifest = yaml.safe_load(file)

    except (OSError, yaml.YAMLError) as error:
        raise RuntimeError(
            "Unable to load the PHOENIX build Job template."
        ) from error

    if not isinstance(manifest, dict):
        raise RuntimeError("Invalid PHOENIX build Job template.")

    metadata = manifest.get("metadata", {})

    if (
        metadata.get("name") != BUILD_JOB_NAME
        or metadata.get("namespace") != BUILD_NAMESPACE
    ):
        raise RuntimeError(
            "Build Job template identity does not match PHOENIX."
        )

    return manifest


def get_build_status(job):
    """Convert Kubernetes Job conditions into a readable status."""

    status = job.status

    if status is None:
        return "Pending"

    conditions = status.conditions or []

    for condition in conditions:
        if condition.status != "True":
            continue

        if condition.type == "Complete":
            return "Succeeded"

        if condition.type == "Failed":
            return "Failed"

    if status.succeeded:
        return "Succeeded"

    if status.failed:
        return "Failed"

    if status.active:
        return "Running"

    return "Pending"


def serialize_build(job):
    """Return a consistent API representation of a build."""

    status = job.status

    conditions = []

    if status and status.conditions:
        conditions = [
            {
                "type": condition.type,
                "status": condition.status,
                "reason": condition.reason,
                "message": condition.message,
            }
            for condition in status.conditions
        ]

    def to_iso(value):
        return value.isoformat() if value else None

    return {
        "id": job.metadata.name,
        "namespace": job.metadata.namespace,
        "status": get_build_status(job),
        "created_at": to_iso(job.metadata.creation_timestamp),
        "started_at": to_iso(
            status.start_time if status else None
        ),
        "completed_at": to_iso(
            status.completion_time if status else None
        ),
        "active": status.active or 0 if status else 0,
        "succeeded": status.succeeded or 0 if status else 0,
        "failed": status.failed or 0 if status else 0,
        "conditions": conditions,
        "repository": (
            "https://github.com/chaudhary-akash-001/"
            "phoenix-cloud-platform"
        ),
        "source_ref": "main",
    }


def validate_build_ownership(job):
    """Ensure the Job belongs to PHOENIX."""

    labels = job.metadata.labels or {}

    if (
        job.metadata.name != BUILD_JOB_NAME
        or labels.get("app.kubernetes.io/managed-by") != "phoenix"
        or labels.get("app.kubernetes.io/name") != BUILD_JOB_NAME
    ):
        raise BuildNotFoundError(
            "Build not found or not managed by PHOENIX."
        )


def create_build():
    """
    Create the fixed PHOENIX GitHub build Job.

    Only one instance is allowed at a time.
    """

    batch_api, _ = get_build_kubernetes_clients()

    existing = batch_api.list_namespaced_job(
        namespace=BUILD_NAMESPACE,
        label_selector=BUILD_LABEL_SELECTOR,
    )

    if any(
        job.metadata.name == BUILD_JOB_NAME
        for job in existing.items
    ):
        raise BuildAlreadyExistsError(
            "A PHOENIX build already exists. "
            "Inspect or remove it before starting another build."
        )

    manifest = load_build_template()

    try:
        created_job = batch_api.create_namespaced_job(
            namespace=BUILD_NAMESPACE,
            body=manifest,
        )

    except ApiException as error:
        if error.status == 409:
            raise BuildAlreadyExistsError(
                "A PHOENIX build already exists."
            ) from error

        raise

    return {
        "message": "PHOENIX build Job created successfully.",
        "build": serialize_build(created_job),
    }


def list_builds():
    """List PHOENIX-managed build Jobs."""

    batch_api, _ = get_build_kubernetes_clients()

    result = batch_api.list_namespaced_job(
        namespace=BUILD_NAMESPACE,
        label_selector=BUILD_LABEL_SELECTOR,
    )

    builds = []

    for job in result.items:
        try:
            validate_build_ownership(job)
            builds.append(serialize_build(job))
        except BuildNotFoundError:
            continue

    return {
        "namespace": BUILD_NAMESPACE,
        "count": len(builds),
        "builds": builds,
    }


def get_build(build_name):
    """Retrieve one PHOENIX build."""

    if build_name != BUILD_JOB_NAME:
        raise BuildNotFoundError("Build not found.")

    batch_api, _ = get_build_kubernetes_clients()

    try:
        job = batch_api.read_namespaced_job(
            name=BUILD_JOB_NAME,
            namespace=BUILD_NAMESPACE,
        )

    except ApiException as error:
        if error.status == 404:
            raise BuildNotFoundError("Build not found.") from error

        raise

    validate_build_ownership(job)

    return serialize_build(job)


def get_build_logs(build_name, tail_lines=200):
    """Retrieve checkout and BuildKit logs for the controlled Job."""

    build = get_build(build_name)

    _, core_api = get_build_kubernetes_clients()

    pods = core_api.list_namespaced_pod(
        namespace=BUILD_NAMESPACE,
        label_selector=f"job-name={BUILD_JOB_NAME}",
    )

    if not pods.items:
        return {
            "build": build_name,
            "status": build["status"],
            "message": "Build Pod is not available yet.",
            "checkout_source": None,
            "buildkit": None,
        }

    pod = pods.items[0]
    logs = {}

    for container_name in ("checkout-source", "buildkit"):
        try:
            logs[container_name] = (
                core_api.read_namespaced_pod_log(
                    name=pod.metadata.name,
                    namespace=BUILD_NAMESPACE,
                    container=container_name,
                    tail_lines=tail_lines,
                    timestamps=True,
                )
            )

        except ApiException as error:
            if error.status in (400, 404):
                logs[container_name] = (
                    "Logs are not available yet."
                )
            else:
                raise

    return {
        "build": build_name,
        "pod": pod.metadata.name,
        "status": build["status"],
        "checkout_source": logs["checkout-source"],
        "buildkit": logs["buildkit"],
    }


def delete_build(build_name):
    """Delete only the fixed PHOENIX-managed build Job."""

    if build_name != BUILD_JOB_NAME:
        raise BuildNotFoundError("Build not found.")

    batch_api, _ = get_build_kubernetes_clients()

    try:
        job = batch_api.read_namespaced_job(
            name=BUILD_JOB_NAME,
            namespace=BUILD_NAMESPACE,
        )

    except ApiException as error:
        if error.status == 404:
            raise BuildNotFoundError("Build not found.") from error

        raise

    validate_build_ownership(job)

    batch_api.delete_namespaced_job(
        name=BUILD_JOB_NAME,
        namespace=BUILD_NAMESPACE,
        propagation_policy="Foreground",
    )

    return {
        "id": BUILD_JOB_NAME,
        "namespace": BUILD_NAMESPACE,
        "status": "deletion_requested",
    }
