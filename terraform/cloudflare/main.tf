terraform {
  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "< 5.26.0" # Avoid spurious DNS updates from include_shadow_metadata.
    }
  }
}
