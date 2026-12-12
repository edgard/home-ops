{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "victoria-metrics-scrape",
    "namespace": "platform-system"
  },
  "data": {
    "scrape.yaml": importstr "../config/scrape.yaml"
  }
}
