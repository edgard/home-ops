{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "forgejo-bootstrap",
    "namespace": "selfhosted"
  },
  "data": {
    "app.ini": importstr "../config/app.ini",
    "check.php": importstr "../scripts/check.php",
    "start.sh": importstr "../scripts/start.sh",
    "sendmail.sh": importstr "../scripts/sendmail.sh"
  }
}
