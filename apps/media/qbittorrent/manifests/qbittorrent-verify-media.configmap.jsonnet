{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "qbittorrent-verify-media",
    "namespace": "media",
    "annotations": {
      "argocd.argoproj.io/sync-wave": "-1"
    }
  },
  "data": {
    "verify-media.sh": importstr "../../scripts/verify-media.sh"
  }
}
