{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "grafana-alerts",
    "namespace": "platform-system"
  },
  "data": {
    "notifications.yaml": importstr "../alerting/notifications.yaml",
    "rules.yaml": importstr "../alerting/rules.yaml"
  }
}
