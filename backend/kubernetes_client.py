
from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException
from kubernetes.client.rest import ApiException


APP_NAMESPACE = "phoenix-apps"


def get_kubernetes_clients():
    """
    Connect using PHOENIX Core's Kubernetes ServiceAccount.
    """
    try:
        config.load_incluster_config()
    except ConfigException:
        raise RuntimeError(
            "PHOENIX must run inside a Kubernetes Pod "
            "with a valid ServiceAccount."
        )

    apps_api = client.AppsV1Api()
    core_api = client.CoreV1Api()

    return apps_api, core_api



def list_app_deployments():
    """
    List only PHOENIX-managed deployments and their status.
    """
    apps_api, _ = get_kubernetes_clients()

    deployments = apps_api.list_namespaced_deployment(
        namespace=APP_NAMESPACE,
        label_selector="app.kubernetes.io/managed-by=phoenix",
    )

    results = []

    for deployment in deployments.items:
        desired = deployment.spec.replicas or 0
        ready = deployment.status.ready_replicas or 0
        available = deployment.status.available_replicas or 0

        status = (
            "Ready"
            if desired > 0 and ready >= desired
            else "Progressing"
        )

        results.append({
            "name": deployment.metadata.name,
            "image": deployment.spec.template.spec.containers[0].image,
            "replicas": desired,
            "ready_replicas": ready,
            "available_replicas": available,
            "status": status,
            "created_at": (
                deployment.metadata.creation_timestamp.isoformat()
                if deployment.metadata.creation_timestamp
                else None
            ),
        })

    return results


def create_app_deployment(request):
    """
    Create a security-constrained Kubernetes Deployment.
    """
    apps_api, _ = get_kubernetes_clients()

    labels = {
        "app.kubernetes.io/managed-by": "phoenix",
        "app.kubernetes.io/name": request.name,
    }

    container = client.V1Container(
        name=request.name,
        image=request.image,
        image_pull_policy="IfNotPresent",
        ports=[
            client.V1ContainerPort(
                container_port=request.container_port,
                protocol="TCP",
            )
        ],
        resources=client.V1ResourceRequirements(
            requests={
                "cpu": "50m",
                "memory": "64Mi",
            },
            limits={
                "cpu": "250m",
                "memory": "128Mi",
            },
        ),
        security_context=client.V1SecurityContext(
            allow_privilege_escalation=False,
            run_as_non_root=True,
            run_as_user=10001,
            run_as_group=10001,
            capabilities=client.V1Capabilities(
                drop=["ALL"]
            ),
            seccomp_profile=client.V1SeccompProfile(
                type="RuntimeDefault"
            ),
        ),
    )

    pod_spec = client.V1PodSpec(
        containers=[container],
        automount_service_account_token=False,
        security_context=client.V1PodSecurityContext(
            run_as_non_root=True,
            run_as_user=10001,
            run_as_group=10001,
            seccomp_profile=client.V1SeccompProfile(
                type="RuntimeDefault"
            ),
        ),
    )

    deployment = client.V1Deployment(
        metadata=client.V1ObjectMeta(
            name=request.name,
            namespace=APP_NAMESPACE,
            labels=labels,
        ),
        spec=client.V1DeploymentSpec(
            replicas=request.replicas,
            selector=client.V1LabelSelector(
                match_labels=labels
            ),
            template=client.V1PodTemplateSpec(
                metadata=client.V1ObjectMeta(
                    labels=labels
                ),
                spec=pod_spec,
            ),
        ),
    )

    return apps_api.create_namespaced_deployment(
        namespace=APP_NAMESPACE,
        body=deployment,
    )


def create_app_service(request):
    """
    Create an internal ClusterIP Service for an application.
    """
    _, core_api = get_kubernetes_clients()

    labels = {
        "app.kubernetes.io/managed-by": "phoenix",
        "app.kubernetes.io/name": request.name,
    }

    service = client.V1Service(
        metadata=client.V1ObjectMeta(
            name=request.name,
            namespace=APP_NAMESPACE,
            labels=labels,
        ),
        spec=client.V1ServiceSpec(
            type="ClusterIP",
            selector=labels,
            ports=[
                client.V1ServicePort(
                    name="http",
                    port=80,
                    target_port=request.container_port,
                    protocol="TCP",
                )
            ],
        ),
    )

    return core_api.create_namespaced_service(
        namespace=APP_NAMESPACE,
        body=service,
    )


def create_app_resources(request):
    """
    Create Deployment and Service together.
    Roll back the Deployment if Service creation fails.
    """
    apps_api, _ = get_kubernetes_clients()

    deployment = create_app_deployment(request)

    try:
        service = create_app_service(request)

    except ApiException:
        try:
            apps_api.delete_namespaced_deployment(
                name=request.name,
                namespace=APP_NAMESPACE,
            )
        except ApiException:
            pass

        raise

    return {
        "name": request.name,
        "namespace": APP_NAMESPACE,
        "deployment": deployment.metadata.name,
        "service": service.metadata.name,
        "replicas": request.replicas,
        "image": request.image,
        "status": "created",
    }
def delete_app_resources(name):
    """
    Delete only PHOENIX-managed application resources.
    Verify ownership before deleting anything.
    """
    apps_api, core_api = get_kubernetes_clients()

    deployment = apps_api.read_namespaced_deployment(
        name=name,
        namespace=APP_NAMESPACE,
    )

    service = core_api.read_namespaced_service(
        name=name,
        namespace=APP_NAMESPACE,
    )

    deployment_labels = deployment.metadata.labels or {}
    service_labels = service.metadata.labels or {}

    if (
        deployment_labels.get("app.kubernetes.io/managed-by") != "phoenix"
        or deployment_labels.get("app.kubernetes.io/name") != name
    ):
        raise PermissionError(
            "Deployment is not managed by PHOENIX."
        )

    if (
        service_labels.get("app.kubernetes.io/managed-by") != "phoenix"
        or service_labels.get("app.kubernetes.io/name") != name
    ):
        raise PermissionError(
            "Service is not managed by PHOENIX."
        )

    core_api.delete_namespaced_service(
        name=name,
        namespace=APP_NAMESPACE,
    )

    apps_api.delete_namespaced_deployment(
        name=name,
        namespace=APP_NAMESPACE,
    )

    return {
        "name": name,
        "status": "deletion_requested",
    }
def scale_app_deployment(name, replicas):
    """
    Scale only PHOENIX-managed applications.
    """

    apps_api, _ = get_kubernetes_clients()

    deployment = apps_api.read_namespaced_deployment(
        name=name,
        namespace=APP_NAMESPACE,
    )

    labels = deployment.metadata.labels or {}

    if (
        labels.get("app.kubernetes.io/managed-by") != "phoenix"
        or labels.get("app.kubernetes.io/name") != name
    ):
        raise PermissionError(
            "This application is not managed by PHOENIX."
        )

    updated = apps_api.patch_namespaced_deployment(
        name=name,
        namespace=APP_NAMESPACE,
        body={
            "spec": {
                "replicas": replicas
            }
        },
    )

    return {
        "name": name,
        "namespace": APP_NAMESPACE,
        "desired_replicas": updated.spec.replicas,
        "status": "scaling_requested",
    }
def get_app_logs(name, tail_lines=100):
    """
    Retrieve logs only from PHOENIX-managed applications.
    """

    apps_api, core_api = get_kubernetes_clients()

    # Verify that the Deployment exists.
    deployment = apps_api.read_namespaced_deployment(
        name=name,
        namespace=APP_NAMESPACE,
    )

    labels = deployment.metadata.labels or {}

    # Verify PHOENIX ownership.
    if (
        labels.get("app.kubernetes.io/managed-by") != "phoenix"
        or labels.get("app.kubernetes.io/name") != name
    ):
        raise PermissionError(
            "This application is not managed by PHOENIX."
        )

    # Find only pods belonging to this application.
    pods = core_api.list_namespaced_pod(
        namespace=APP_NAMESPACE,
        label_selector=(
            f"app.kubernetes.io/managed-by=phoenix,"
            f"app.kubernetes.io/name={name}"
        ),
    )

    results = []

    for pod in pods.items:

        pod_name = pod.metadata.name

        try:
            log_content = core_api.read_namespaced_pod_log(
                name=pod_name,
                namespace=APP_NAMESPACE,
                container=name,
                tail_lines=tail_lines,
                timestamps=True,
            )

            results.append({
                "pod": pod_name,
                "status": pod.status.phase,
                "logs": log_content,
            })

        except ApiException as error:
            results.append({
                "pod": pod_name,
                "status": pod.status.phase,
                "error": "Unable to retrieve logs from this pod.",
            })

    return {
        "application": name,
        "namespace": APP_NAMESPACE,
        "pod_count": len(results),
        "logs": results,
    }
