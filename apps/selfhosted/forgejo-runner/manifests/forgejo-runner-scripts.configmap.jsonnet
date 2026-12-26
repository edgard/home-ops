{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "forgejo-runner-scripts",
    "namespace": "selfhosted"
  },
  "data": {
    "dind.sh": importstr "../scripts/dind.sh",
    "supervise.sh": importstr "../scripts/supervise.sh"
  }
}
