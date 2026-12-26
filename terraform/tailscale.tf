locals {
  gateway    = "192.168.1.241"
  dns_server = "192.168.1.1"
}

provider "tailscale" {
  oauth_client_id     = var.tailscale_client_id
  oauth_client_secret = var.tailscale_client_secret
  tailnet             = "-"
}

resource "tailscale_dns_preferences" "config" {
  magic_dns = true
}

resource "tailscale_dns_split_nameservers" "edgard_org" {
  domain      = "edgard.org"
  nameservers = [local.dns_server]
}

resource "tailscale_acl" "policy" {
  acl = jsonencode({
    "tagOwners" : {
      "tag:k8s-router" : ["autogroup:admin"],
      "tag:hermes" : ["autogroup:owner"],
    },
    "acls" : [
      { "action" : "accept", "src" : ["*"], "dst" : ["${local.gateway}:80", "${local.gateway}:443"] },
      { "action" : "accept", "src" : ["autogroup:owner"], "proto" : "tcp", "dst" : ["${local.gateway}:22"] },
      { "action" : "accept", "src" : ["*"], "dst" : ["${local.dns_server}:53"] },
      { "action" : "accept", "src" : ["autogroup:owner"], "proto" : "tcp", "dst" : ["tag:hermes:22", "tag:hermes:443"] },
    ],
    "autoApprovers" : {
      "routes" : {
        "${local.gateway}/32" : ["tag:k8s-router"],
        "${local.dns_server}/32" : ["tag:k8s-router"],
      },
    },
  })
}
