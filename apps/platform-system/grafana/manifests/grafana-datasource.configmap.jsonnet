{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "grafana-datasource",
    "namespace": "platform-system"
  },
  "data": {
    "metrics.yaml": importstr "../config/metrics.yaml"
  }
}
