{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "grafana-dashboards",
    "namespace": "platform-system"
  },
  "data": {
    "uptime.json": importstr "../dashboards/uptime.json",
    "talos.json": importstr "../dashboards/talos.json",
    "workloads.json": importstr "../dashboards/workloads.json"
  }
}
