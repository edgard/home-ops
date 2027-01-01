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

# integrations/github 6.13.0 accepts this field but omits it from both
# calculateSecurityAndAnalysis and flattenSecurityAndAnalysis. Own only this leaf.
resource "restful_resource" "generic_secrets" {
  for_each = local.repositories

  path          = "/repos/edgard/${github_repository.public[each.key].name}"
  create_method = "PATCH"
  update_method = "PATCH"
  # Never delete the parent repository, even if the resource block is removed.
  delete_method = "PATCH"
  delete_body   = {}
  output_attrs  = ["security_and_analysis.secret_scanning_non_provider_patterns.status"]
  body = {
    security_and_analysis = {
      secret_scanning_non_provider_patterns = { status = "enabled" }
    }
  }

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
