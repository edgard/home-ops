{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "recyclarr-config",
    "namespace": "media"
  },
  "data": {
    "settings.yml": importstr "../config/settings.yml",
    "recyclarr.yml": importstr "../config/recyclarr.yml"
  }
}
