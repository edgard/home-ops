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

    required_status_checks {
      strict_required_status_checks_policy = true

      required_check {
        context        = "Quality Gate"
        integration_id = 15368 # GitHub Actions
      }
    }
  }
}
