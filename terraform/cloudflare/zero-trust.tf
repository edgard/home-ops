variable "zero_trust" {
  type = object({
    account_id = string
    team_name  = string
    luna = optional(object({
      tunnel_id        = string
      service_token_id = string
      publish_dns      = optional(bool, false)
    }))
  })
  default = null
}

# Account-wide and independent of Luna. Do not select or change a billing plan.
resource "cloudflare_zero_trust_organization" "homelab" {
  count = var.zero_trust == null ? 0 : 1

  account_id  = var.zero_trust.account_id
  name        = var.zero_trust.team_name
  auth_domain = "${var.zero_trust.team_name}.cloudflareaccess.com"

  lifecycle {
    prevent_destroy = true
  }
}
