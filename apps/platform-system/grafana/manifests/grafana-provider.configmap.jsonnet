{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "grafana-provider",
    "namespace": "platform-system"
  },
  "data": {
    "dashboards.yaml": importstr "../config/dashboards.yaml"
  }
}
