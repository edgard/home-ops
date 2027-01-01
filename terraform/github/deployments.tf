locals {
  deployment_environments = {
    homepage        = "github-pages"
    iperf3_exporter = "release-please"
    routesmith      = "desktop-release"
  }
}

resource "github_repository_environment" "deployment" {
  for_each = local.deployment_environments

  repository        = github_repository.public[each.key].name
  environment       = each.value
  can_admins_bypass = false

  deployment_branch_policy {
    protected_branches     = false
    custom_branch_policies = true
  }
}

resource "github_repository_environment_deployment_policy" "default" {
  for_each = github_repository_environment.deployment

  repository     = each.value.repository
  environment    = each.value.environment
  branch_pattern = github_branch_default.default[each.key].branch
}
