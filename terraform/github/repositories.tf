locals {
  repositories = {
    home-ops = {
      description        = "Home infra and lab configuration"
      topics             = ["ansible", "argocd", "gitops", "homelab", "k8s-at-home", "kubernetes", "terraform"]
      allow_auto_merge   = true
      allow_rebase_merge = false
      squash_message     = "BLANK"
      pin_actions        = true
    }
    iperf3_exporter = {
      description = "Simple server that probes iPerf3 endpoints and exports results via HTTP for Prometheus consumption"
      topics      = ["go", "iperf3", "iperf3-exporter", "metrics", "prometheus", "prometheus-exporter"]
    }
    routesmith = {
      description = "A desktop app for organizing planned Komoot rides on macOS, Windows and Linux. Sort routes into folders, compare tracks and elevation, export GPX, and review or automate edits."
      topics = [
        "automation", "bike-routes", "cross-platform", "cycling",
        "deduplication", "desktop-app", "elevation-profile", "gpui",
        "gpui-kit", "gpx", "komoot", "linux",
        "macos", "native-gui", "openai", "openstreetmap",
        "route-management", "rust", "waypoints", "windows",
      ]
    }
    dotfiles = {
      description          = "This is my dotfile repo. There are many like it, but this one is mine."
      topics               = ["chezmoi", "dotfiles"]
      vulnerability_alerts = true
    }
    homepage = {
      description = "Personal homepage website"
      topics      = ["github-pages", "personal", "website"]
    }
  }
}

resource "github_repository" "public" {
  for_each = local.repositories

  name        = each.key
  description = each.value.description
  topics      = each.value.topics
  visibility  = "public"

  has_issues      = true
  has_wiki        = false
  has_projects    = false
  has_discussions = false

  allow_merge_commit          = false
  allow_squash_merge          = true
  allow_rebase_merge          = lookup(each.value, "allow_rebase_merge", true)
  allow_auto_merge            = lookup(each.value, "allow_auto_merge", false)
  allow_update_branch         = true
  delete_branch_on_merge      = true
  squash_merge_commit_title   = "PR_TITLE"
  squash_merge_commit_message = lookup(each.value, "squash_message", "PR_BODY")
  web_commit_signoff_required = false

  security_and_analysis {
    secret_scanning {
      status = "enabled"
    }
    secret_scanning_push_protection {
      status = "enabled"
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "github_branch_default" "default" {
  for_each = local.repositories

  repository = github_repository.public[each.key].name
  branch     = "master"
}

resource "github_repository_pages" "homepage" {
  repository     = github_repository.public["homepage"].name
  build_type     = "legacy"
  cname          = "www.edgard.org"
  https_enforced = true
  public         = true

  source {
    branch = github_branch_default.default["homepage"].branch
    path   = "/"
  }
}
