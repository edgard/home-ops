{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "grafana-linear",
    "namespace": "platform-system"
  },
  "data": {
    "relay.py": importstr "../scripts/relay.py"
  }
}
