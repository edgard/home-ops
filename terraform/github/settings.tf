resource "github_actions_repository_permissions" "actions" {
  for_each = local.repositories

  repository           = github_repository.public[each.key].name
  enabled              = true
  allowed_actions      = "all"
  sha_pinning_required = lookup(each.value, "pin_actions", false)
}

resource "github_workflow_repository_permissions" "workflow" {
  for_each = local.repositories

  repository                       = github_repository.public[each.key].name
  default_workflow_permissions     = "write"
  can_approve_pull_request_reviews = true
}

resource "github_repository_vulnerability_alerts" "alerts" {
  for_each = local.repositories

  repository = github_repository.public[each.key].name
  enabled    = lookup(each.value, "vulnerability_alerts", false)
}

resource "github_repository_dependabot_security_updates" "updates" {
  for_each = local.repositories

  repository = github_repository.public[each.key].name
  enabled    = false
}
