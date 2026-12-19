{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "t3-network",
    "namespace": "selfhosted"
  },
  "data": {
    "agent-network.sh": importstr "../../scripts/agent-network.sh"
  }
}
