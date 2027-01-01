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

# A failed check must stop the plan before any changes to release protection.
data "restful_resource" "immutable_releases" {
  for_each = local.release_repositories

  id = "/repos/edgard/${github_repository.public[each.key].name}/immutable-releases"

  lifecycle {
    postcondition {
      condition     = self.output.enabled == true
      error_message = "Restore immutable releases in ${each.key} before publishing."
    }
  }
}

locals {
  default_codeql = {
    dotfiles        = ["actions", "javascript-typescript", "python"]
    homepage        = ["actions", "javascript-typescript", "python"]
    iperf3_exporter = ["actions", "go", "python"]
  }
}

# GitHub can add languages and aliases. Check required coverage as a subset.
data "restful_resource" "codeql" {
  for_each = local.repositories

  id = "/repos/edgard/${github_repository.public[each.key].name}/code-scanning/default-setup"

  lifecycle {
    postcondition {
      condition = contains(keys(local.default_codeql), each.key) ? (
        self.output.state == "configured" &&
        alltrue([for language in local.default_codeql[each.key] : contains(self.output.languages, language)])
      ) : self.output.state == "not-configured"
      error_message = "Check CodeQL setup and required languages for ${each.key}. Advanced workflows require default setup to be off."
    }
  }
}
