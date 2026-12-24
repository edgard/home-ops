# Use an existing dedicated, remotely managed tunnel and service token.
# Only identifiers belong in the plan. No token lookup or secret generation.
variable "luna" {
  type = object({
    account_id       = string
    team_name        = string
    tunnel_id        = string
    service_token_id = string
    publish_dns      = optional(bool, false)
  })
  default = null
}

locals {
  luna_host = "api.edgard.org"
  luna      = var.luna == null ? {} : { api = var.luna }
}

resource "cloudflare_zero_trust_access_application" "luna" {
  for_each = local.luna

  account_id                  = each.value.account_id
  type                        = "self_hosted"
  name                        = "Luna parcel API"
  domain                      = local.luna_host
  app_launcher_visible        = false
  options_preflight_bypass    = false
  allow_authenticate_via_warp = false
  policies = [{
    name       = "Luna service token only"
    decision   = "non_identity"
    precedence = 1
    include    = [{ service_token = { token_id = each.value.service_token_id } }]
  }]
}

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "luna" {
  for_each = local.luna

  account_id = each.value.account_id
  tunnel_id  = each.value.tunnel_id
  config = {
    ingress = [
      {
        hostname = local.luna_host
        service  = "https://luna-origin.platform-system.svc.cluster.local:443"
        origin_request = {
          http_host_header   = local.luna_host
          origin_server_name = local.luna_host
          no_tls_verify      = false
          access = {
            required  = true
            team_name = each.value.team_name
            aud_tag   = [cloudflare_zero_trust_access_application.luna[each.key].aud]
          }
        }
      },
      { service = "http_status:404" }
    ]
  }
}

resource "cloudflare_dns_record" "luna" {
  for_each = { for key, settings in local.luna : key => settings if settings.publish_dns }

  zone_id = var.zone_id
  name    = local.luna_host
  type    = "CNAME"
  content = "${each.value.tunnel_id}.cfargotunnel.com"
  ttl     = 1
  proxied = true

  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.luna]
}
