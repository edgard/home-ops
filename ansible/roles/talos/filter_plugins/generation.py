"""Check the Kubernetes image tags in a generated Talos machine config."""

KUBERNETES_COMPONENTS = {
    "KubeAPIServerConfig",
    "KubeControllerManagerConfig",
    "KubeletConfig",
    "KubeProxyConfig",
    "KubeSchedulerConfig",
}


def talos_kubernetes_images_match(documents, version):
    seen = set()
    for document in documents:
        kind = document.get("kind")
        if kind not in KUBERNETES_COMPONENTS:
            continue
        image = document.get("image")
        if (
            kind in seen
            or not isinstance(image, str)
            or not image.endswith(f":{version}")
        ):
            return False
        seen.add(kind)
    return seen == KUBERNETES_COMPONENTS


class FilterModule:
    def filters(self):
        return {"talos_kubernetes_images_match": talos_kubernetes_images_match}
