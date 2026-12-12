{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "homeassistant-config",
    "namespace": "home-automation"
  },
  "data": {
    "configuration.yaml": importstr "../config/configuration.yaml"
  }
}
