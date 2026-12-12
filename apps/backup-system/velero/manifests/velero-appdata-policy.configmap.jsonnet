{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "velero-appdata-policy",
    "namespace": "backup-system"
  },
  "data": {
    "policies.yaml": importstr "../config/policies.yaml"
  }
}
