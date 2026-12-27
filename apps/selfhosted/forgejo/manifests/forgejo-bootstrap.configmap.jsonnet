{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "forgejo-bootstrap",
    "namespace": "selfhosted"
  },
  "data": {
    "app.ini": importstr "../config/app.ini",
    "start.sh": importstr "../scripts/start.sh",
    "sendmail.sh": importstr "../scripts/sendmail.sh"
  }
}
