# The GitHub provider does not expose these repository Actions permissions.
resource "restful_resource" "retention" {
  for_each = local.repositories

  path = "/repos/edgard/${github_repository.public[each.key].name}/actions/permissions/artifact-and-log-retention"
  body = { days = 90 }

  lifecycle {
    prevent_destroy = true
  }
}

resource "restful_resource" "fork_approval" {
  for_each = local.repositories

  path = "/repos/edgard/${github_repository.public[each.key].name}/actions/permissions/fork-pr-contributor-approval"
  body = { approval_policy = "all_external_contributors" }

  lifecycle {
    prevent_destroy = true
  }
}

data "restful_resource" "private_reporting" {
  for_each = local.repositories

  id = "/repos/edgard/${github_repository.public[each.key].name}/private-vulnerability-reporting"

  lifecycle {
    postcondition {
      condition     = self.output.enabled == true
      error_message = "Enable private vulnerability reporting in ${each.key} before relying on its SECURITY.md link."
    }
  }
}
