{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "github-drift",
    "namespace": "selfhosted"
  },
  "data": {
    "audit.py": importstr "../scripts/audit.py"
  }
}
