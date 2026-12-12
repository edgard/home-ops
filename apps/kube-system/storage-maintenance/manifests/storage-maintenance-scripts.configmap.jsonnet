{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "storage-maintenance-scripts",
    "namespace": "kube-system"
  },
  "data": {
    "run": importstr "../scripts/run.sh"
  }
}
