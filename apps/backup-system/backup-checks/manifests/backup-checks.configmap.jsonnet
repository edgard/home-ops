{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "backup-checks",
    "namespace": "backup-system"
  },
  "data": {
    "hermes_capture.py": importstr "../scripts/hermes_capture.py",
    "kopia.sh": importstr "../scripts/kopia.sh",
    "coverage.py": importstr "../scripts/coverage.py"
  }
}
