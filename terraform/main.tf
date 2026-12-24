terraform {
  # OpenTofu version - manually managed (Renovate excludes Terraform CLI versions)
  required_version = ">= 1.10.0"

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "5.30.0"
    }
    tailscale = {
      source  = "tailscale/tailscale"
      version = "0.30.0"
    }
  }

  backend "s3" {
    bucket = "shadowhausterraform"
    key    = "homelab/terraform.tfstate"
    region = "eu-central-003"

    # B2 needs its regional S3 endpoint and skips unsupported AWS validations.
    endpoints = {
      s3 = "https://s3.eu-central-003.backblazeb2.com"
    }

    skip_credentials_validation = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_metadata_api_check     = true
  }
}

provider "cloudflare" {
  api_token = var.cloudflare_api_token
}

variable "zero_trust" {
  description = "Optional Cloudflare organization and Luna identifiers. Never supply token values."
  type = object({
    account_id = string
    team_name  = optional(string, "edgard")
    luna = optional(object({
      tunnel_id        = string
      service_token_id = string
      publish_dns      = optional(bool, false)
    }))
  })
  default = null

  validation {
    condition = var.zero_trust == null ? true : (
      can(regex("^[a-f0-9]{32}$", var.zero_trust.account_id)) &&
      can(regex("^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", var.zero_trust.team_name)) &&
      (var.zero_trust.luna == null ? true : alltrue([
        for id in [var.zero_trust.luna.tunnel_id, var.zero_trust.luna.service_token_id] :
        can(regex("^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$", id))
      ]))
    )
    error_message = "Supply an account ID and DNS-safe team slug. Luna requires both resource UUIDs, not credentials."
  }
}

module "cloudflare" {
  source     = "./cloudflare"
  zero_trust = var.zero_trust

  # DNS resources store the zone ID as a sensitive attribute in state.
  zone_id = sensitive(var.cloudflare_zone_id)
}
