{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "doop-config",
    "namespace": "selfhosted"
  },
  "data": {
    "release.mjs": importstr "../scripts/release.mjs",
    "build.sh": importstr "../scripts/build.sh",
    "privacy.mjs": importstr "../scripts/privacy.mjs",
    "enroll.mjs": importstr "../scripts/enroll.mjs",
    "init.sql": importstr "../scripts/init.sql"
  }
}
