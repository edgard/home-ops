{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "backup-store-scripts",
    "namespace": "backup-system"
  },
  "data": {
    "bucket-policy.json": importstr "../config/bucket-policy.json",
    "identity": importstr "../scripts/identity.sh",
    "mirror": importstr "../scripts/mirror.sh",
    "mount-check": importstr "../scripts/mount-check.sh",
    "provision": importstr "../scripts/provision.sh",
    "replicate": importstr "../scripts/replicate.sh",
    "snapshot": importstr "../scripts/snapshot.sh"
  }
}
