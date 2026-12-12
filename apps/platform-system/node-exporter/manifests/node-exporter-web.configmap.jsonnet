{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "node-exporter-web",
    "namespace": "platform-system"
  },
  "data": {
    "web.yaml": importstr "../config/web.yaml"
  }
}
