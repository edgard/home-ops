terraform {
  # OpenTofu version - manually managed (Renovate excludes Terraform CLI versions)
  required_version = ">= 1.10.0"

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "5.30.0"
    }
    github = {
      source  = "integrations/github"
      version = "6.13.0"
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

module "cloudflare" {
  source = "./cloudflare"

  # DNS resources store the zone ID as a sensitive attribute in state.
  zone_id = sensitive(var.cloudflare_zone_id)
}

provider "github" {
  owner = "edgard"
}

module "github" {
  source = "./github"
}
