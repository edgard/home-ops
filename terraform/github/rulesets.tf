resource "github_repository_ruleset" "default" {
  for_each = local.repositories

  repository  = github_repository.public[each.key].name
  name        = "Default Protection"
  target      = "branch"
  enforcement = "active"

  conditions {
    ref_name {
      include = ["~DEFAULT_BRANCH"]
      exclude = []
    }
  }

  rules {
    deletion                = true
    non_fast_forward        = true
    required_linear_history = true

    pull_request {
      allowed_merge_methods             = ["squash"]
      required_approving_review_count   = 0
      required_review_thread_resolution = true
    }

    required_code_scanning {
      required_code_scanning_tool {
        tool                      = "CodeQL"
        alerts_threshold          = "errors"
        security_alerts_threshold = "high_or_higher"
      }
    }

    required_status_checks {
      strict_required_status_checks_policy = true

      required_check {
        context        = "Quality Gate"
        integration_id = 15368 # GitHub Actions
      }
    }
  }
}

locals {
  release_repositories = toset(["iperf3_exporter", "routesmith"])
}

resource "github_repository_ruleset" "release_tags" {
  for_each = local.release_repositories

  repository  = github_repository.public[each.key].name
  name        = "Release Tag Protection"
  target      = "tag"
  enforcement = "active"

  conditions {
    ref_name {
      # The exporter has published both prefixed and unprefixed versions.
      include = ["refs/tags/v[0-9]*.[0-9]*.[0-9]*", "refs/tags/[0-9]*.[0-9]*.[0-9]*"]
      exclude = []
    }
  }

  rules {
    update   = true
    deletion = true
  }
}
