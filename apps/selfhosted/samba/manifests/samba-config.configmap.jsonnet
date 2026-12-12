{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "samba-config",
    "namespace": "selfhosted"
  },
  "data": {
    "smb.conf": importstr "../config/smb.conf",
    "start": importstr "../scripts/start.sh"
  }
}
