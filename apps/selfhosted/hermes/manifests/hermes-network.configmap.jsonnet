{
  "apiVersion": "v1",
  "kind": "ConfigMap",
  "metadata": {
    "name": "hermes-network",
    "namespace": "selfhosted"
  },
  "data": {
    "agent-network.sh": importstr "../../scripts/agent-network.sh"
  }
}
