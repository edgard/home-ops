{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "velero-node-agent",
    "namespace": "backup-system"
  },
  "data": {
    "config.json": importstr "../config/config.json"
  }
}
