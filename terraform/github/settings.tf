resource "github_actions_repository_permissions" "actions" {
  for_each = local.repositories

  repository           = github_repository.public[each.key].name
  enabled              = true
  allowed_actions      = "all"
  sha_pinning_required = true
}

resource "github_workflow_repository_permissions" "workflow" {
  for_each = local.repositories

  repository                       = github_repository.public[each.key].name
  default_workflow_permissions     = "read"
  can_approve_pull_request_reviews = false
}

resource "github_repository_vulnerability_alerts" "alerts" {
  for_each = local.repositories

  repository = github_repository.public[each.key].name
  enabled    = true
}

resource "github_repository_dependabot_security_updates" "updates" {
  for_each = local.repositories

  repository = github_repository.public[each.key].name
  enabled    = false
}
