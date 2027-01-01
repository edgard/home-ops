locals {
  # Routesmith has no ruleset. Preserve the existing exceptions during adoption.
  protections = {
    home-ops = {
      name   = "Default Protection"
      checks = ["Quality Gate"]
      pull_request = {
        methods         = ["squash"]
        resolve_threads = true
      }
    }
    iperf3_exporter = {
      name   = "Master Protection"
      checks = ["build", "lint", "test"]
    }
    dotfiles = {
      name               = "Master Protection"
      admin_bypass       = true
      block_force_pushes = false
      pull_request = {
        methods         = ["squash", "rebase"]
        resolve_threads = false
      }
    }
    homepage = {
      name = "Master Protection"
    }
  }
}

resource "github_repository_ruleset" "default" {
  for_each = local.protections

  repository  = github_repository.public[each.key].name
  name        = each.value.name
  target      = "branch"
  enforcement = "active"

  conditions {
    ref_name {
      include = ["~DEFAULT_BRANCH"]
      exclude = []
    }
  }

  dynamic "bypass_actors" {
    for_each = lookup(each.value, "admin_bypass", false) ? [true] : []
    content {
      actor_type  = "RepositoryRole"
      actor_id    = 5 # Repository administrators
      bypass_mode = "always"
    }
  }

  rules {
    deletion                = true
    required_linear_history = true
    non_fast_forward        = lookup(each.value, "block_force_pushes", true)

    dynamic "pull_request" {
      for_each = try([each.value.pull_request], [])
      content {
        allowed_merge_methods             = pull_request.value.methods
        required_approving_review_count   = 0
        required_review_thread_resolution = pull_request.value.resolve_threads
      }
    }

    dynamic "required_status_checks" {
      for_each = try([each.value.checks], [])
      content {
        strict_required_status_checks_policy = true

        dynamic "required_check" {
          for_each = required_status_checks.value
          content {
            context        = required_check.value
            integration_id = 15368 # GitHub Actions
          }
        }
      }
    }
  }
}
