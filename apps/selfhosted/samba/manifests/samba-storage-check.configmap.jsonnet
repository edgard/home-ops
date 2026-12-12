{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "samba-storage-check",
    "namespace": "selfhosted"
  },
  "data": {
    "verify": importstr "../scripts/verify.sh"
  }
}
