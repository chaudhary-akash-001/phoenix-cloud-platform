from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException


def get_kubernetes_clients():
    """
    Connect to Kubernetes using the Pod's ServiceAccount.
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
    List deployments managed in the phoenix-apps namespace.
    """
    apps_api, _ = get_kubernetes_clients()

    deployments = apps_api.list_namespaced_deployment(
        namespace="phoenix-apps"
    )

    return [
        {
            "name": deployment.metadata.name,
            "replicas": deployment.spec.replicas,
            "ready_replicas": deployment.status.ready_replicas or 0,
        }
        for deployment in deployments.items
    ]
