{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "backup-checks",
    "namespace": "backup-system"
  },
  "data": {
    "kopia.sh": importstr "../scripts/kopia.sh",
    "coverage.py": importstr "../scripts/coverage.py"
  }
}
